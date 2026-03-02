"""Pytest fixtures for meeting processor tests."""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch

from app.main import app


@pytest_asyncio.fixture
async def client(tmp_path):
    """HTTP test client with local storage in tmp_path."""
    with patch("app.core.config.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
        with patch("app.services.meeting_service.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
            with patch("app.core.storage.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                    yield ac
