"""Pydantic schemas for chat requests."""

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    """Request body for the placeholder chat endpoint."""

    message: str = Field(..., min_length=1, max_length=2000)

    @field_validator("message")
    @classmethod
    def message_must_not_be_whitespace(cls, value: str) -> str:
        """Reject messages that contain no non-whitespace characters."""
        if not value.strip():
            raise ValueError("Message must not be empty or whitespace only.")
        return value
