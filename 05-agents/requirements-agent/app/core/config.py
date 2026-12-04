"""
Application configuration.
Loads .env first (base defaults), then .env.{ENVIRONMENT} on top (overrides).
Set ENVIRONMENT=local (dev) or ENVIRONMENT=production before starting the service.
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

    # Claude API
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_EXTRACTION_MODEL: str = "claude-haiku-4-5-20251001"
    CLAUDE_MAX_TOKENS: int = 8192

    # S3 / Storage
    S3_BUCKET: str = "exotica-ade-data"
    AWS_REGION: str = "ca-central-1"
    # Set in .env.local -> local filesystem. Unset in .env.production -> real S3.
    LOCAL_STORAGE_PATH: Optional[str] = None

    # Prompt file path -- auto-finds 01-prompts/ file if not set
    REQUIREMENTS_PROMPT_PATH: Optional[str] = None

    # Gate 1 webhook (N8N) -- fires on approval
    GATE1_WEBHOOK_URL: Optional[str] = None


settings = Settings()
