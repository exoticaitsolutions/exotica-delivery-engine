"""GET /health — service liveness check."""

from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """Returns service status and configuration."""
    return {
        "status": "healthy",
        "service": "meeting-processor",
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT,
        "storage_mode": "local" if settings.LOCAL_STORAGE_PATH else "s3",
    }
