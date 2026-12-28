"""Optional OpenAI SDK client configuration."""

from openai import OpenAI

from app.core.config import settings


openai_client: OpenAI | None = None

if settings.openai_api_key and settings.openai_api_key.strip():
    openai_client = OpenAI(api_key=settings.openai_api_key)
