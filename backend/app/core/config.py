"""Backend settings loaded from environment variables and backend/.env."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration."""

    app_name: str = "WordPress AI Chatbot Backend"
    debug: bool = False
    openai_api_key: str | None = None
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"
    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "wordpress_ai_chatbot"
    database_user: str = "dixitgupta"
    database_password: str | None = None

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
