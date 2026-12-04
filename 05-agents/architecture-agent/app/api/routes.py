"""Router registration."""

from fastapi import APIRouter
from app.api.endpoints import health, architecture

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(architecture.router, tags=["architecture"])
