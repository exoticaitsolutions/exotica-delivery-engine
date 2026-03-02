"""
Configuration from environment variables.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Scraper pipeline settings."""

    SCRAPER_NAME: str = "exotica-scraper"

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

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
