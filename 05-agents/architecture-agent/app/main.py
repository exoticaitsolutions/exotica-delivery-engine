"""
Architecture Agent Service -- Exotica Autonomous Delivery Engine.
Reads approved PRD, calls Claude Sonnet, generates CLAUDE.md + infra-spec.json.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
import time

from app.api.routes import router
from app.core.config import settings
from app.core.logging import configure_logging

configure_logging()

app = FastAPI(
    title="Architecture Agent Service",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_process_time(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    response.headers["X-Process-Time"] = str(round((time.time() - start) * 1000, 1))
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception {} {}: {}", request.method, request.url, exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.include_router(router)


@app.on_event("startup")
async def startup():
    logger.info("Architecture Agent Service started")
