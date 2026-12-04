"""Request IDs, error responses and logging setup."""

import pytest
from fastapi import APIRouter
from httpx import ASGITransport, AsyncClient

from app.core import logging as app_logging
from app.core.config import settings
from app.main import REQUEST_ID_HEADER, app

failing_router = APIRouter()


@failing_router.get("/_test/boom")
async def boom():
    raise RuntimeError("database password is hunter2")


app.include_router(failing_router)


async def test_generates_request_id(client: AsyncClient):
    response = await client.get("/health")
    assert len(response.headers[REQUEST_ID_HEADER]) == 36


async def test_reuses_caller_request_id(client: AsyncClient):
    response = await client.get("/health", headers={REQUEST_ID_HEADER: "abc-123"})
    assert response.headers[REQUEST_ID_HEADER] == "abc-123"


async def test_replaces_oversized_request_id(client: AsyncClient):
    response = await client.get("/health", headers={REQUEST_ID_HEADER: "x" * 500})
    assert response.headers[REQUEST_ID_HEADER] != "x" * 500


async def test_unhandled_error_hides_details_and_returns_request_id():
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/_test/boom", headers={REQUEST_ID_HEADER: "req-1"})
    assert response.status_code == 500
    body = response.json()
    assert body == {
        "error": {"code": "INTERNAL_ERROR", "message": "Internal server error"},
        "requestId": "req-1",
    }
    assert "hunter2" not in response.text
    assert "RuntimeError" not in response.text


@pytest.mark.parametrize("log_format", ["json", "text"])
def test_configure_logging_for_each_format(monkeypatch, capsys, log_format):
    monkeypatch.setattr(settings, "LOG_FORMAT", log_format)
    app_logging.configure_logging()
    app_logging.logger.info("hello")
    out = capsys.readouterr().out
    assert "hello" in out
    assert out.lstrip().startswith("{") is (log_format == "json")
