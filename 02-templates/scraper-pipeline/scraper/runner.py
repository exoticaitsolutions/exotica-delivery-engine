"""
Pipeline orchestrator — connects scraper to DB writer.
Implements the scrape → clean → write pattern.
"""

from loguru import logger
from scraper.scrapers.example_scraper import ExampleScraper
from scraper.writers.db_writer import DatabaseWriter
from scraper.core.database import get_db_session


async def run_pipeline() -> dict:
    """
    Full pipeline: scrape → clean → write to DB.
    Returns summary dict with records_written count.
    """
    records_written = 0

    async with get_db_session() as session:
        writer = DatabaseWriter(session)

        async with ExampleScraper() as scraper:
            logger.info("Starting scrape...")
            raw_items = await scraper.scrape()
            logger.info(f"Scraped {len(raw_items)} raw items")

            for item in raw_items:
                cleaned = scraper.clean(item)
                if cleaned:
                    await writer.write(cleaned)
                    records_written += 1

        await session.commit()
        logger.info(f"Committed {records_written} records to DB")

    return {"records_written": records_written}
