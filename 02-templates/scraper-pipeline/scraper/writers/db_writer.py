"""
Database writer — saves cleaned scraper output to PostgreSQL.
"""

from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert
from loguru import logger

from scraper.models.scraped_item import ScrapedItem


class DatabaseWriter:
    """
    Writes cleaned items to the database.
    Uses INSERT ... ON CONFLICT DO NOTHING for idempotency.
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self._written = 0
        self._skipped = 0

    async def write(self, item: dict[str, Any]) -> None:
        """
        Insert a single cleaned item into the DB.
        Skips duplicates silently (upsert with DO NOTHING).
        """
        stmt = insert(ScrapedItem).values(**item)
        stmt = stmt.on_conflict_do_nothing(index_elements=["title"])

        result = await self.session.execute(stmt)
        if result.rowcount:
            self._written += 1
            logger.debug(f"Wrote: {item.get('title', '?')[:60]}")
        else:
            self._skipped += 1

    @property
    def stats(self) -> dict:
        """Return write statistics."""
        return {"written": self._written, "skipped_duplicates": self._skipped}
