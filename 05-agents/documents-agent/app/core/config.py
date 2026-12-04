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
    CLAUDE_DOCUMENTS_MODEL: str = "claude-haiku-4-5-20251001"
    CLAUDE_MAX_TOKENS: int = 4096

    # S3 / Storage
    S3_BUCKET: str = "exotica-ade-data"
    AWS_REGION: str = "ca-central-1"
    # Set in .env.local -> local filesystem. Unset in .env.production -> real S3.
    LOCAL_STORAGE_PATH: Optional[str] = None

    # Access. Hashed bearer tokens, "name:sha256,..." (see app/core/ade_common.py).
    # Empty = every endpoint except /health answers 503.
    ADE_API_TOKENS: str = ""
    # Browser origins allowed to call this service. None by default: no UI calls it.
    CORS_ORIGINS: list[str] = []
    # Return mock LLM output when ANTHROPIC_API_KEY is empty. Tests and demos only.
    ADE_ALLOW_MOCK_LLM: bool = False

    # Prompt file paths -- auto-finds 01-prompts/ file if not set
    SOW_PROMPT_PATH: Optional[str] = None
    HLR_PROMPT_PATH: Optional[str] = None

    # Approval webhooks (N8N)
    GATE_SOW_WEBHOOK_URL: Optional[str] = None
    GATE_HLR_WEBHOOK_URL: Optional[str] = None


settings = Settings()
