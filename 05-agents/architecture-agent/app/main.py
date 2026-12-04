"""
Architecture Agent Service -- Exotica Autonomous Delivery Engine.
Reads approved PRD, calls Claude Sonnet, generates CLAUDE.md + infra-spec.json.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
import time

from app.api.routes import router
from app.core.ade_common import LLMOutputError, llm_error_handler, parse_token_spec
from app.core.config import settings
from app.core.logging import configure_logging

configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    parse_token_spec(settings.ADE_API_TOKENS)  # malformed tokens stop the service here
    if not settings.ADE_API_TOKENS.strip():
        logger.warning("ADE_API_TOKENS is empty: every endpoint except /health answers 503")
    logger.info("Architecture Agent Service started")
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Architecture Agent Service",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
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


app.add_exception_handler(LLMOutputError, llm_error_handler)
app.include_router(router)
