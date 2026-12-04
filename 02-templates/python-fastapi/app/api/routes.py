"""
API router — registers all route modules.
"""

from fastapi import APIRouter

from app.api.endpoints import health

router = APIRouter()

router.include_router(health.router, tags=["health"])
# Add your feature routers here:
# router.include_router(items.router, prefix="/items", tags=["items"])
