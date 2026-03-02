"""
Health check endpoint.
GET /health — returns service status, version, and DB connectivity.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from loguru import logger

from app.core.database import get_db
from app.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    """
    Service health check.
    Returns 200 if service is up and database is reachable.
    Returns 503 if database is unreachable (caught by global handler).
    """
    # Verify DB connection
    await db.execute(text("SELECT 1"))
    logger.debug("Health check passed")

    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }
