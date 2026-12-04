"""
Scraper pipeline entry point.
Exotica IT Solutions — scraper-pipeline scaffold template.
Run via: python -m scraper.main
Or scheduled via ECS Scheduled Task (EventBridge cron).
"""

import asyncio
import sys
from loguru import logger

from scraper.core.config import settings
from scraper.core.logging import configure_logging
from scraper.runner import run_pipeline


async def main() -> None:
    """Main entry point — runs the full scrape + write pipeline."""
    configure_logging()
    logger.info(f"Starting scraper pipeline: {settings.SCRAPER_NAME}")

    try:
        results = await run_pipeline()
        logger.info(f"Pipeline complete. Records written: {results['records_written']}")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
