"""Loguru logging setup."""

import sys
from loguru import logger
from app.core.config import settings


def configure_logging():
    logger.remove()
    if settings.ENVIRONMENT == "production":
        logger.add(sys.stdout, level="INFO", serialize=True, diagnose=False)
    else:
        logger.add(
            sys.stdout,
            diagnose=False,  # never print variable values (client data, keys) in tracebacks
            format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> — <level>{message}</level>",
            level="DEBUG",
            colorize=True,
        )
