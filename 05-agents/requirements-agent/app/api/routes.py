"""Router registration."""

from fastapi import APIRouter
from app.api.endpoints import health, requirements

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(requirements.router, tags=["requirements"])
