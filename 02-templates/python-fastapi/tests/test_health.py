"""Health and readiness endpoints."""

from httpx import AsyncClient
from sqlalchemy.exc import OperationalError

from app.core.database import get_db
from app.main import app


async def test_health_reports_service_without_touching_database(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert {"service", "version", "environment"} <= body.keys()


async def test_ready_when_database_answers(client: AsyncClient):
    response = await client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "checks": {"database": "ok"}}


class _BrokenSession:
    async def execute(self, *_args, **_kwargs):
        raise OperationalError("SELECT 1", {}, OSError("connection refused"))


async def test_ready_returns_503_when_database_is_down(client: AsyncClient):
    async def broken_db():
        yield _BrokenSession()

    app.dependency_overrides[get_db] = broken_db
    response = await client.get("/ready")
    assert response.status_code == 503
    assert response.json()["checks"] == {"database": "error"}
