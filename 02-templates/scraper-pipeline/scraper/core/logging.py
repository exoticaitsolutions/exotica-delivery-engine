"""
Loguru logging configuration.
"""

import sys
from loguru import logger
from scraper.core.config import settings


def configure_logging():
    """Configure loguru for the scraper pipeline."""
    logger.remove()
    logger.add(
        sys.stdout,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan> — <level>{message}</level>",
        level="INFO",
        colorize=True,
    )
    logger.add(
        "logs/scraper.log",
        rotation="100 MB",
        retention="7 days",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name} — {message}",
    )
