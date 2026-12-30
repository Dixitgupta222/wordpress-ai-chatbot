"""Delete a knowledge document within one service-owned transaction."""

from dataclasses import dataclass
from typing import Literal

from sqlalchemy.orm import Session

from app.repositories import KnowledgeDocumentRepository


@dataclass(frozen=True)
class DocumentDeletionResult:
    """Summary of a completed knowledge document deletion."""

    document_id: int
    status: Literal["deleted"]


class KnowledgeDocumentDeletionNotFoundError(Exception):
    """Raised when the requested knowledge document does not exist."""


def delete_document(session: Session, document_id: int) -> DocumentDeletionResult:
    """Delete a document and its cascaded chunks atomically.

    The service owns the transaction. The repository flushes the document
    deletion but does not commit; PostgreSQL removes associated chunks through
    the existing foreign-key ``ON DELETE CASCADE`` when this transaction
    commits. Any exception causes the transaction context to roll back.
    """
    if isinstance(document_id, bool) or not isinstance(document_id, int) or document_id <= 0:
        raise ValueError("Document ID must be a positive integer.")

    repository = KnowledgeDocumentRepository(session)
    with session.begin():
        deleted = repository.delete(document_id)
        if not deleted:
            raise KnowledgeDocumentDeletionNotFoundError(
                f"Knowledge document with ID {document_id} does not exist."
            )

    return DocumentDeletionResult(document_id=document_id, status="deleted")
