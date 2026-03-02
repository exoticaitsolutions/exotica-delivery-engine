"""
Loguru logging configuration.
JSON output in production, human-readable in development.
"""

import sys
from loguru import logger
from app.core.config import settings


def configure_logging():
    """Set up loguru with appropriate format for the environment."""
    logger.remove()

    if settings.ENVIRONMENT == "production":
        logger.add(
            sys.stdout,
            format='{"time":"{time:YYYY-MM-DD HH:mm:ss}","level":"{level}","message":"{message}","module":"{module}"}',
            level="INFO",
            serialize=True,
        )
    else:
        logger.add(
            sys.stdout,
            format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> — <level>{message}</level>",
            level="DEBUG",
            colorize=True,
        )

    return logger
