from fastapi import APIRouter
from app.api.endpoints import health, documents

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(documents.router, tags=["documents"])
