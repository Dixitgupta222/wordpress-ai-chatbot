"""Database access methods for knowledge chunks."""

from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import KnowledgeChunk, KnowledgeDocument


class KnowledgeChunkRepository:
    """Persist and retrieve chunks using a caller-owned SQLAlchemy session."""

    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def _validate_embedding(embedding: Sequence[float]) -> None:
        dimension = KnowledgeChunk.__table__.c.embedding.type.dim
        if len(embedding) != dimension:
            raise ValueError(f"Embedding must contain exactly {dimension} values.")

    def create(
        self,
        *,
        document_id: int,
        chunk_index: int,
        content: str,
        embedding: Sequence[float],
    ) -> KnowledgeChunk:
        """Add and flush a chunk in the current transaction."""
        self._validate_embedding(embedding)
        chunk = KnowledgeChunk(
            document_id=document_id,
            chunk_index=chunk_index,
            content=content,
            embedding=list(embedding),
        )
        self.session.add(chunk)
        self.session.flush()
        return chunk

    def get_by_id(self, chunk_id: int) -> KnowledgeChunk | None:
        """Return the chunk with this primary key, if it exists."""
        return self.session.get(KnowledgeChunk, chunk_id)

    def get_by_document_id(self, document_id: int) -> list[KnowledgeChunk]:
        """Return a document's chunks ordered by their chunk index."""
        statement = (
            select(KnowledgeChunk)
            .where(KnowledgeChunk.document_id == document_id)
            .order_by(KnowledgeChunk.chunk_index)
        )
        return list(self.session.scalars(statement).all())

    def get_similar_chunks(
        self, query_embedding: Sequence[float], limit: int = 5
    ) -> list[KnowledgeChunk]:
        """Return active-document chunks ordered by cosine distance to a query."""
        self._validate_embedding(query_embedding)
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("Result limit must be a positive integer.")

        cosine_distance = KnowledgeChunk.embedding.cosine_distance(list(query_embedding))
        statement = (
            select(KnowledgeChunk)
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .where(KnowledgeDocument.is_active.is_(True))
            .order_by(cosine_distance.asc())
            .limit(limit)
        )
        return list(self.session.scalars(statement).all())

    def delete_by_document_id(self, document_id: int) -> int:
        """Delete a document's chunks and return the number of rows deleted."""
        self.session.flush()
        statement = (
            delete(KnowledgeChunk)
            .where(KnowledgeChunk.document_id == document_id)
            .execution_options(synchronize_session="fetch")
        )
        result = self.session.execute(statement)
        return max(result.rowcount or 0, 0)
