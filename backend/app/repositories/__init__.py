"""Database repositories for backend models."""

from app.repositories.knowledge_document_repository import KnowledgeDocumentRepository
from app.repositories.knowledge_chunk_repository import KnowledgeChunkRepository

__all__ = ["KnowledgeDocumentRepository", "KnowledgeChunkRepository"]
