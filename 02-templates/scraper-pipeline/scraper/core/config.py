"""
Application configuration.
Loads .env first (base defaults), then .env.{ENVIRONMENT} on top (overrides).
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

    SCRAPER_NAME: str = "exotica-scraper"
    ENVIRONMENT: str = _env

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/scraper"

    # Target
    TARGET_URL: str = "https://example.com"
    MAX_PAGES: int = 10
    REQUEST_DELAY_SECONDS: float = 1.0

    # Playwright
    HEADLESS: bool = True
    BROWSER_TIMEOUT_MS: int = 30000

    # Optional proxy
    PROXY_URL: Optional[str] = None


settings = Settings()
