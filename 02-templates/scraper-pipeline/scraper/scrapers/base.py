"""
Base scraper class — all scrapers inherit from this.
Override scrape() and clean() in subclasses.
"""

from abc import ABC, abstractmethod
from typing import Any
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from loguru import logger

from scraper.core.config import settings


class BaseScraper(ABC):
    """
    Base scraper using Playwright.
    Use as async context manager: async with MyScraper() as scraper:
    """

    def __init__(self):
        self._playwright = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None

    async def __aenter__(self):
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(
            headless=settings.HEADLESS,
            proxy={"server": settings.PROXY_URL} if settings.PROXY_URL else None,
        )
        self._context = await self._browser.new_context(
            user_agent="Mozilla/5.0 (compatible; ExoticaBot/1.0)",
        )
        return self

    async def __aexit__(self, *args):
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def new_page(self) -> Page:
        """Create a new browser page."""
        page = await self._context.new_page()
        page.set_default_timeout(settings.BROWSER_TIMEOUT_MS)
        return page

    @abstractmethod
    async def scrape(self) -> list[dict[str, Any]]:
        """
        Scrape the target and return a list of raw item dicts.
        Must be implemented by each scraper subclass.
        """
        ...

    @abstractmethod
    def clean(self, raw_item: dict[str, Any]) -> dict[str, Any] | None:
        """
        Clean and validate a single raw item.
        Return None to skip the item (bad data, duplicate, etc).
        """
        ...
