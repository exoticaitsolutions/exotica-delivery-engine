"""Application configuration from environment variables."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DEBUG: bool = False
    ENVIRONMENT: str = "production"

    # Claude API
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_CLEANING_MODEL: str = "claude-haiku-4-5-20251001"
    CLAUDE_MAX_TOKENS: int = 4096

    # S3 / Storage
    S3_BUCKET: str = "exotica-ade-data"
    AWS_REGION: str = "ca-central-1"
    # When set, saves to local filesystem instead of S3 (dev mode)
    LOCAL_STORAGE_PATH: Optional[str] = "/tmp/ade-data"

    # Webhook
    GATE1_WEBHOOK_URL: Optional[str] = None

    # File limits
    MAX_FILE_SIZE_MB: int = 50

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
