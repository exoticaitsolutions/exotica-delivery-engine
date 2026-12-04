"""
Example scraper — demonstrates the Playwright + clean pattern.
Replace with your actual target URL and selectors.
"""

import asyncio
from typing import Any
from loguru import logger

from scraper.scrapers.base import BaseScraper
from scraper.core.config import settings


class ExampleScraper(BaseScraper):
    """
    Example: scrapes page titles from a paginated list.
    Replace TARGET_URL, selectors, and data extraction logic.
    """

    async def scrape(self) -> list[dict[str, Any]]:
        """Scrape all pages and return raw item list."""
        items = []
        page = await self.new_page()

        try:
            for page_num in range(1, settings.MAX_PAGES + 1):
                url = f"{settings.TARGET_URL}?page={page_num}"
                logger.info(f"Scraping page {page_num}: {url}")

                await page.goto(url, wait_until="domcontentloaded")

                # Replace these selectors with your actual target selectors
                page_items = await page.evaluate("""
                    () => Array.from(document.querySelectorAll('h2, h3')).map(el => ({
                        title: el.textContent?.trim() || '',
                        url: window.location.href,
                    }))
                """)

                if not page_items:
                    logger.info(f"No items on page {page_num} — stopping")
                    break

                items.extend(page_items)
                logger.debug(f"Page {page_num}: found {len(page_items)} items")

                await asyncio.sleep(settings.REQUEST_DELAY_SECONDS)

        except Exception as e:
            logger.error(f"Scrape error: {e}", exc_info=True)
        finally:
            await page.close()

        return items

    def clean(self, raw_item: dict[str, Any]) -> dict[str, Any] | None:
        """Clean and validate a single scraped item."""
        title = (raw_item.get("title") or "").strip()

        if not title:
            return None  # Skip empty items

        return {
            "title": title,
            "source_url": raw_item.get("url", ""),
        }
