"""Pydantic schemas for knowledge document API operations."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


KnowledgeSourceType = Literal[
    "wordpress_page",
    "wordpress_post",
    "faq",
    "business_info",
]


class KnowledgeDocumentCreateRequest(BaseModel):
    """Request body for creating a knowledge document."""

    source_type: KnowledgeSourceType
    source_identifier: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    source_url: str | None = Field(default=None, min_length=1)

    model_config = ConfigDict(extra="forbid")

    @field_validator("source_identifier", "title", "content", "source_url")
    @classmethod
    def string_fields_must_not_be_whitespace_only(cls, value: str | None) -> str | None:
        """Reject empty strings that pass minimum-length validation."""
        if value is not None and not value.strip():
            raise ValueError("Value must not be empty or whitespace only.")
        return value


class KnowledgeDocumentCreateResponse(BaseModel):
    """Response summary for a knowledge document create attempt."""

    document_id: int
    chunks_created: int
    status: Literal["created", "unchanged"]


class KnowledgeDocumentUpdateRequest(BaseModel):
    """Request body for replacing a knowledge document's content."""

    source_type: KnowledgeSourceType
    source_identifier: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    source_url: str | None = Field(default=None, min_length=1)

    model_config = ConfigDict(extra="forbid")

    @field_validator("source_identifier", "title", "content", "source_url")
    @classmethod
    def string_fields_must_not_be_whitespace_only(cls, value: str | None) -> str | None:
        """Reject empty strings that pass minimum-length validation."""
        if value is not None and not value.strip():
            raise ValueError("Value must not be empty or whitespace only.")
        return value


class KnowledgeDocumentUpdateResponse(BaseModel):
    """Response summary for an update attempt."""

    document_id: int
    chunks_created: int
    status: Literal["updated", "unchanged"]


class KnowledgeDocumentDeleteResponse(BaseModel):
    """Response summary for a deleted knowledge document."""

    document_id: int
    status: Literal["deleted"]
