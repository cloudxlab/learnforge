"""Application configuration loaded from environment / .env file.

Centralising settings here means the rest of the codebase reads from one
typed object instead of scattered os.getenv() calls.
"""
from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Provider selection — auto-detects from available keys when empty.
    learnforge_provider: str = ""

    # API keys
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # Behaviour
    exercises_dir: Path = Field(default=Path("exercises"))
    log_level: str = "WARNING"


_settings: Settings | None = None


def get_settings() -> Settings:
    """Return the singleton Settings instance, loading .env on first call."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
