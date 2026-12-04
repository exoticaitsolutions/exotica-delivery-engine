"""
Application configuration.
Loads .env first (base defaults), then .env.{ENVIRONMENT} on top (overrides).
Set ENVIRONMENT=local (dev) or ENVIRONMENT=production before starting the service.
"""

import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

# Read ENVIRONMENT from the shell BEFORE pydantic-settings initialises.
# This selects which secondary .env file to layer on top of .env.
_env = os.environ.get("ENVIRONMENT", "local")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # .env = base defaults (committed, no secrets)
        # .env.local or .env.production = overrides (gitignored, has real keys)
        # Later entries win on conflict. Missing files silently ignored.
        env_file=(".env", f".env.{_env}"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    DEBUG: bool = False
    ENVIRONMENT: str = _env

    # Claude API
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_CLEANING_MODEL: str = "claude-haiku-4-5-20251001"
    CLAUDE_MAX_TOKENS: int = 4096

    # S3 / Storage
    S3_BUCKET: str = "exotica-ade-data"
    AWS_REGION: str = "ca-central-1"
    # Set in .env.local → uses local filesystem. Unset in .env.production → uses real S3.
    LOCAL_STORAGE_PATH: Optional[str] = None

    # Access. Hashed bearer tokens, "name:sha256,..." (see app/core/ade_common.py).
    # Empty = every endpoint except /health answers 503.
    ADE_API_TOKENS: str = ""
    # Browser origins allowed to call this service. None by default: no UI calls it.
    CORS_ORIGINS: list[str] = []
    # Return mock LLM output when ANTHROPIC_API_KEY is empty. Tests and demos only.
    ADE_ALLOW_MOCK_LLM: bool = False

    # Webhook (N8N Gate 1 trigger — Week 4)
    GATE1_WEBHOOK_URL: Optional[str] = None

    # File limits
    MAX_FILE_SIZE_MB: int = 50

    # Week 2: audio upload via OpenAI Whisper
    OPENAI_API_KEY: str = ""
    WHISPER_MODE: str = "api"  # "api" = OpenAI, "local" = faster-whisper


settings = Settings()
