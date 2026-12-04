"""
FastAPI application entry point.
Exotica IT Solutions: python-fastapi scaffold template.
"""

import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from app.api.routes import router
from app.core.config import settings
from app.core.logging import configure_logging

REQUEST_ID_HEADER = "X-Request-ID"
MAX_REQUEST_ID_LENGTH = 128

configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    logger.info("Starting {} v{}", settings.APP_NAME, settings.APP_VERSION)
    yield
    logger.info("Shutting down {}", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    """Give each request an ID (reused from the caller if sane) and log its outcome."""
    incoming = request.headers.get(REQUEST_ID_HEADER, "")
    is_usable = 0 < len(incoming) <= MAX_REQUEST_ID_LENGTH and incoming.isprintable()
    request_id = incoming if is_usable else str(uuid.uuid4())
    request.state.request_id = request_id
    start = time.perf_counter()
    with logger.contextualize(request_id=request_id):
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "{} {} -> {} in {}ms",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
    response.headers[REQUEST_ID_HEADER] = request_id
    response.headers["X-Process-Time"] = str(duration_ms)
    return response


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception) -> JSONResponse:
    """Log the full error; tell the client only that it failed and how to reference it."""
    request_id = getattr(request.state, "request_id", None)
    with logger.contextualize(request_id=request_id):
        logger.opt(exception=exc).error(
            "Unhandled error on {} {}", request.method, request.url.path
        )
    return JSONResponse(
        status_code=500,
        content={
            "error": {"code": "INTERNAL_ERROR", "message": "Internal server error"},
            "requestId": request_id,
        },
        headers={REQUEST_ID_HEADER: request_id} if request_id else None,
    )


app.include_router(router)
