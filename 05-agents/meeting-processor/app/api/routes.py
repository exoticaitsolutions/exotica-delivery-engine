"""Router registration."""

from fastapi import APIRouter, Depends
from app.api.endpoints import health, process_meeting
from app.core.ade_common import require_user

router = APIRouter()
router.include_router(health.router, tags=["health"])
# Everything except /health needs an ADE API token.
router.include_router(process_meeting.router, tags=["meeting"], dependencies=[Depends(require_user)])
