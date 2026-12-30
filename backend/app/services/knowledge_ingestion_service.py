"""Create new knowledge documents and their chunks atomically."""

import hashlib
from dataclasses import dataclass
from typing import Literal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.repositories import KnowledgeChunkRepository, KnowledgeDocumentRepository
from app.services.embedding_service import generate_embedding
from app.services.text_chunking_service import chunk_text


_SOURCE_TYPES = frozenset(
    {"wordpress_page", "wordpress_post", "faq", "business_info"}
)
_DOCUMENT_IDENTITY_CONSTRAINT = "uq_knowledge_documents_source_identity"


@dataclass(frozen=True)
class IngestionResult:
    """Summary of a new or unchanged document ingestion attempt."""

    document_id: int
    chunks_created: int
    status: Literal["created", "unchanged"]


class DocumentContentChangedError(Exception):
    """Raised when a known source has changed content.

    Updating existing knowledge documents is intentionally outside this
    ingestion workflow. The caller can handle this state explicitly.
    """


def _is_document_identity_conflict(error: IntegrityError) -> bool:
    """Return whether PostgreSQL reports the source identity unique constraint."""
    original_error = error.orig
    sqlstate = getattr(original_error, "sqlstate", None) or getattr(
        original_error, "pgcode", None
    )
    diagnostics = getattr(original_error, "diag", None)
    constraint_name = getattr(diagnostics, "constraint_name", None)
    return (
        sqlstate == "23505"
        and constraint_name == _DOCUMENT_IDENTITY_CONSTRAINT
    )


def _result_for_existing(
    document_id: int,
    existing_content_hash: str,
    content_hash: str,
    source_type: str,
    source_identifier: str,
) -> IngestionResult:
    if existing_content_hash != content_hash:
        raise DocumentContentChangedError(
            f"Knowledge source {source_type!r} with identifier "
            f"{source_identifier!r} already exists with different content; "
            "updating existing documents is not supported by this workflow."
        )
    return IngestionResult(document_id=document_id, chunks_created=0, status="unchanged")


def ingest_document(
    session: Session,
    *,
    source_type: str,
    source_identifier: str,
    title: str,
    content: str,
    source_url: str | None = None,
) -> IngestionResult:
    """Create a new document with chunks using the supplied idle session.

    This service owns transaction boundaries. It performs a short initial
    lookup, generates chunks and embeddings outside a transaction, then
    rechecks the source and writes the document plus every chunk in one
    transaction. Repositories flush but do not commit. Any failure during the
    write transaction causes SQLAlchemy's transaction context to roll back all
    document and chunk writes.
    """
    if not isinstance(source_type, str) or source_type not in _SOURCE_TYPES:
        raise ValueError("Source type must be one of the supported knowledge sources.")
    if not isinstance(source_identifier, str) or not source_identifier.strip():
        raise ValueError("Source identifier must be a non-empty string.")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Title must be a non-empty string.")
    if not isinstance(content, str):
        raise TypeError("Content must be a string.")
    if not content.strip():
        raise ValueError("Content must contain non-whitespace text.")
    if source_url is not None and (
        not isinstance(source_url, str) or not source_url.strip()
    ):
        raise ValueError("Source URL must be a non-empty string when provided.")

    content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    document_repository = KnowledgeDocumentRepository(session)

    with session.begin():
        existing = document_repository.get_by_source(source_type, source_identifier)
        existing_snapshot = (
            (existing.id, existing.content_hash) if existing is not None else None
        )

    if existing_snapshot is not None:
        return _result_for_existing(
            *existing_snapshot,
            content_hash,
            source_type,
            source_identifier,
        )

    chunks = chunk_text(content)
    if not chunks:
        raise ValueError("Content did not produce any text chunks.")

    # Ollama calls can be slow; finish them before starting the write transaction.
    embeddings = [generate_embedding(chunk) for chunk in chunks]

    chunk_repository = KnowledgeChunkRepository(session)
    try:
        with session.begin():
            existing = document_repository.get_by_source(source_type, source_identifier)
            if existing is not None:
                return _result_for_existing(
                    existing.id,
                    existing.content_hash,
                    content_hash,
                    source_type,
                    source_identifier,
                )

            document = document_repository.create(
                source_type=source_type,
                source_identifier=source_identifier,
                title=title,
                content_hash=content_hash,
                source_url=source_url,
            )
            for chunk_index, (chunk_content, embedding) in enumerate(
                zip(chunks, embeddings, strict=True)
            ):
                chunk_repository.create(
                    document_id=document.id,
                    chunk_index=chunk_index,
                    content=chunk_content,
                    embedding=embedding,
                )

            result = IngestionResult(
                document_id=document.id,
                chunks_created=len(chunks),
                status="created",
            )
        return result
    except IntegrityError as error:
        if not _is_document_identity_conflict(error):
            raise

        # A concurrent insert can win after the in-transaction identity check.
        # The failed write transaction has rolled back before this recheck.
        with session.begin():
            existing = document_repository.get_by_source(source_type, source_identifier)
            if existing is None:
                raise
            return _result_for_existing(
                existing.id,
                existing.content_hash,
                content_hash,
                source_type,
                source_identifier,
            )
