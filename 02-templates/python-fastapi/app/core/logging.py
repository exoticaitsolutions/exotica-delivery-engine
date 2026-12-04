"""
Loguru logging configuration.

JSON lines when deployed (or LOG_FORMAT=json), so CloudWatch can query fields;
human-readable locally. Every line carries request_id when logged inside a
request (see app.main).
"""

import sys

from loguru import logger

from app.core.config import settings

TEXT_FORMAT = (
    "<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{line}</cyan> | {extra} | <level>{message}</level>"
)


def configure_logging() -> None:
    logger.remove()
    if settings.use_json_logs:
        logger.add(sys.stdout, level="INFO", serialize=True, backtrace=False, diagnose=False)
    else:
        logger.add(sys.stdout, level="DEBUG", format=TEXT_FORMAT, colorize=True, diagnose=False)
    logger.configure(extra={"service": settings.APP_NAME, "environment": settings.ENVIRONMENT})
