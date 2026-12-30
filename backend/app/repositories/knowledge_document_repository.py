"""Database access methods for knowledge documents."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import KnowledgeDocument


class KnowledgeDocumentRepository:
    """Persist and retrieve knowledge documents using a caller-owned session.

    Methods flush writes so database errors surface promptly, but they do not
    commit or roll back. The code that owns the session owns the transaction.
    """

    _UPDATE_FIELDS = frozenset(
        {
            "source_type",
            "source_identifier",
            "title",
            "source_url",
            "content_hash",
            "is_active",
        }
    )

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        *,
        source_type: str,
        source_identifier: str,
        title: str,
        content_hash: str,
        source_url: str | None = None,
        is_active: bool = True,
    ) -> KnowledgeDocument:
        """Add a document to the current transaction and return it."""
        document = KnowledgeDocument(
            source_type=source_type,
            source_identifier=source_identifier,
            title=title,
            content_hash=content_hash,
            source_url=source_url,
            is_active=is_active,
        )
        self.session.add(document)
        self.session.flush()
        return document

    def get_by_id(self, document_id: int) -> KnowledgeDocument | None:
        """Return the document with this primary key, if it exists."""
        return self.session.get(KnowledgeDocument, document_id)

    def get_by_source(
        self, source_type: str, source_identifier: str
    ) -> KnowledgeDocument | None:
        """Return a document matching its source type and source identifier."""
        statement = select(KnowledgeDocument).where(
            KnowledgeDocument.source_type == source_type,
            KnowledgeDocument.source_identifier == source_identifier,
        )
        return self.session.scalar(statement)

    def get_by_source_for_update(
        self, source_type: str, source_identifier: str
    ) -> KnowledgeDocument | None:
        """Return and lock a matching document until the transaction ends."""
        statement = (
            select(KnowledgeDocument)
            .where(
                KnowledgeDocument.source_type == source_type,
                KnowledgeDocument.source_identifier == source_identifier,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return self.session.scalar(statement)

    def get_all(self, *, limit: int = 100, offset: int = 0) -> list[KnowledgeDocument]:
        """Return documents in primary-key order with limit/offset pagination."""
        statement = (
            select(KnowledgeDocument)
            .order_by(KnowledgeDocument.id)
            .offset(offset)
            .limit(limit)
        )
        return list(self.session.scalars(statement).all())

    def update(self, document_id: int, **fields: object) -> KnowledgeDocument | None:
        """Update permitted document fields, or return None if not found."""
        unsupported_fields = fields.keys() - self._UPDATE_FIELDS
        if unsupported_fields:
            names = ", ".join(sorted(unsupported_fields))
            raise ValueError(f"Unsupported knowledge document update field(s): {names}")

        document = self.get_by_id(document_id)
        if document is None:
            return None

        for field_name, value in fields.items():
            setattr(document, field_name, value)

        self.session.flush()
        return document

    def delete(self, document_id: int) -> bool:
        """Delete a document in the current transaction; report if it existed."""
        document = self.get_by_id(document_id)
        if document is None:
            return False

        self.session.delete(document)
        self.session.flush()
        return True
