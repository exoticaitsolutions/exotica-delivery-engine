"""Router registration."""

from fastapi import APIRouter
from app.api.endpoints import health, process_meeting

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(process_meeting.router, tags=["meeting"])
