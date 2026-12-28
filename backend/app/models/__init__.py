"""Backend SQLAlchemy model registrations."""

from app.models.base import Base
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument

__all__ = ["Base", "KnowledgeDocument", "KnowledgeChunk"]
