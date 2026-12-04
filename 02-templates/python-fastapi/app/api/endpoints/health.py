"""
Health endpoints.

GET /health: the process is up. Used by the load balancer, so it must not
depend on the database: a database outage would otherwise make every task
fail its health check and get replaced.
GET /ready: dependencies are reachable (database). 503 when not. Used by the
deploy smoke test and by people checking an environment.
"""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from loguru import logger
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


@router.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)) -> JSONResponse:
    try:
        await db.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError) as exc:
        logger.warning("Readiness check failed: database unreachable ({})", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable", "checks": {"database": "error"}},
        )
    return JSONResponse(content={"status": "ready", "checks": {"database": "ok"}})
