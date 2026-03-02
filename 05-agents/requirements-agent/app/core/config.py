"""Application configuration from environment variables."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DEBUG: bool = False
    ENVIRONMENT: str = "production"

    # Claude API
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_EXTRACTION_MODEL: str = "claude-haiku-4-5-20251001"
    CLAUDE_MAX_TOKENS: int = 8192

    # S3 / Storage
    S3_BUCKET: str = "exotica-ade-data"
    AWS_REGION: str = "ca-central-1"
    LOCAL_STORAGE_PATH: Optional[str] = "/tmp/ade-data"

    # Prompt file path (optional override — falls back to embedded prompt)
    REQUIREMENTS_PROMPT_PATH: Optional[str] = None

    # Gate 1 webhook (N8N) — fires on approval
    GATE1_WEBHOOK_URL: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
