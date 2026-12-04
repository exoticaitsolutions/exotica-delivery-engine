"""
Application configuration.
Loads .env first (base defaults), then .env.{ENVIRONMENT} on top (overrides).
Set ENVIRONMENT=local (dev) or ENVIRONMENT=production before starting the service.
"""

import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

_env = os.environ.get("ENVIRONMENT", "local")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", f".env.{_env}"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "exotica-api"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = _env

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/app"

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # Security
    SECRET_KEY: str = "change-me-in-production"


settings = Settings()
