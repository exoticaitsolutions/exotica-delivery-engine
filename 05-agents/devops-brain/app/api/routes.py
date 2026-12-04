"""Router registration."""

from fastapi import APIRouter
from app.api.endpoints import health, devops

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(devops.router, tags=["devops"])
