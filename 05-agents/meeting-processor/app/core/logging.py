"""Loguru logging setup."""

import sys
from loguru import logger
from app.core.config import settings


def configure_logging():
    logger.remove()
    if settings.ENVIRONMENT == "production":
        logger.add(sys.stdout, level="INFO", serialize=True)
    else:
        logger.add(
            sys.stdout,
            format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> — <level>{message}</level>",
            level="DEBUG",
            colorize=True,
        )
