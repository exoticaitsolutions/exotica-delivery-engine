"""Router registration."""

from fastapi import APIRouter, Depends
from app.api.endpoints import health, architecture
from app.core.ade_common import require_user

router = APIRouter()
router.include_router(health.router, tags=["health"])
# Everything except /health needs an ADE API token.
router.include_router(architecture.router, tags=["architecture"], dependencies=[Depends(require_user)])
