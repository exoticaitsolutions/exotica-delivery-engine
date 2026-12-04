"""Router registration."""

from fastapi import APIRouter, Depends
from app.api.endpoints import health, requirements
from app.core.ade_common import require_user

router = APIRouter()
router.include_router(health.router, tags=["health"])
# Everything except /health needs an ADE API token.
router.include_router(requirements.router, tags=["requirements"], dependencies=[Depends(require_user)])
