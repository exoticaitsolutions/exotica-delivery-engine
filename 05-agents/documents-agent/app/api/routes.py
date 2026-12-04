from fastapi import APIRouter, Depends
from app.api.endpoints import health, documents
from app.core.ade_common import require_user

router = APIRouter()
router.include_router(health.router, tags=["health"])
# Everything except /health needs an ADE API token.
router.include_router(documents.router, tags=["documents"], dependencies=[Depends(require_user)])
