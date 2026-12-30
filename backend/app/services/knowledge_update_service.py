"""Replace a knowledge document's content and chunks atomically."""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy.orm import Session

from app.repositories import KnowledgeChunkRepository, KnowledgeDocumentRepository
from app.services.embedding_service import generate_embedding
from app.services.text_chunking_service import chunk_text


_SOURCE_TYPES = frozenset(
    {"wordpress_page", "wordpress_post", "faq", "business_info"}
)


@dataclass(frozen=True)
class DocumentUpdateResult:
    """Summary of an update or unchanged-content result."""

    document_id: int
    chunks_created: int
    status: Literal["updated", "unchanged"]


class KnowledgeDocumentNotFoundError(Exception):
    """Raised when no document matches the requested source identity."""


class ConcurrentKnowledgeDocumentUpdateError(Exception):
    """Raised when a document changes while replacement chunks are prepared."""


@dataclass(frozen=True)
class _DocumentSnapshot:
    document_id: int
    content_hash: str
    title: str
    source_url: str | None
    is_active: bool
    updated_at: datetime


def _snapshot(document: object) -> _DocumentSnapshot:
    return _DocumentSnapshot(
        document_id=document.id,
        content_hash=document.content_hash,
        title=document.title,
        source_url=document.source_url,
        is_active=document.is_active,
        updated_at=document.updated_at,
    )


def update_document(
    session: Session,
    *,
    source_type: str,
    source_identifier: str,
    title: str,
    content: str,
    source_url: str | None = None,
) -> DocumentUpdateResult:
    """Replace a matching document's metadata, chunks, and embeddings.

    The service owns both transaction boundaries. It captures an initial
    document snapshot in a short read transaction, then prepares chunks and
    embeddings without an open transaction. A write transaction locks and
    rechecks the row before deleting old chunks and flushing the replacement
    document and chunks. The transaction context commits on success and rolls
    back all changes if any write fails. The supplied session must be idle.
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

    new_content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    document_repository = KnowledgeDocumentRepository(session)

    with session.begin():
        document = document_repository.get_by_source(source_type, source_identifier)
        if document is None:
            raise KnowledgeDocumentNotFoundError(
                f"No knowledge document exists for source {source_type!r} "
                f"with identifier {source_identifier!r}."
            )
        initial_snapshot = _snapshot(document)

    if initial_snapshot.content_hash == new_content_hash:
        return DocumentUpdateResult(
            document_id=initial_snapshot.document_id,
            chunks_created=0,
            status="unchanged",
        )

    chunks = chunk_text(content)
    if not chunks:
        raise ValueError("Content did not produce any text chunks.")

    # Keep slow Ollama requests outside the write transaction.
    embeddings = [generate_embedding(chunk) for chunk in chunks]
    chunk_repository = KnowledgeChunkRepository(session)

    with session.begin():
        current_document = document_repository.get_by_source_for_update(
            source_type, source_identifier
        )
        if current_document is None:
            raise KnowledgeDocumentNotFoundError(
                f"Knowledge document {source_type!r} with identifier "
                f"{source_identifier!r} was removed during the update."
            )
        if _snapshot(current_document) != initial_snapshot:
            raise ConcurrentKnowledgeDocumentUpdateError(
                f"Knowledge document {source_type!r} with identifier "
                f"{source_identifier!r} changed while replacement content was prepared."
            )

        chunk_repository.delete_by_document_id(initial_snapshot.document_id)
        document_repository.update(
            initial_snapshot.document_id,
            title=title,
            source_url=source_url,
            content_hash=new_content_hash,
        )
        for chunk_index, (chunk_content, embedding) in enumerate(
            zip(chunks, embeddings, strict=True)
        ):
            chunk_repository.create(
                document_id=initial_snapshot.document_id,
                chunk_index=chunk_index,
                content=chunk_content,
                embedding=embedding,
            )

    return DocumentUpdateResult(
        document_id=initial_snapshot.document_id,
        chunks_created=len(chunks),
        status="updated",
    )
