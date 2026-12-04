"""
Application configuration for DevOps Brain service.
"""

import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

_env = os.environ.get("ENVIRONMENT", "local")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", f".env.{_env}"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    DEBUG: bool = False
    ENVIRONMENT: str = _env

    # Claude API -- used only for fallback repo-scan classification
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_CLASSIFICATION_MODEL: str = "claude-haiku-4-5-20251001"
    CLAUDE_MAX_TOKENS: int = 2048

    # S3 / Storage
    S3_BUCKET: str = "exotica-ade-data"
    AWS_REGION: str = "ca-central-1"
    LOCAL_STORAGE_PATH: Optional[str] = None


settings = Settings()
