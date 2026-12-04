"""Pytest fixtures for meeting processor tests."""

# Tests must never reach Anthropic, AWS, n8n or real project files. Set safe
# values before the app reads its settings (environment beats .env files).
import hashlib
import os
import tempfile

TEST_TOKEN = "test-token"
AUTH = {"Authorization": f"Bearer {TEST_TOKEN}"}
os.environ.pop("AWS_PROFILE", None)
os.environ.update(
    {
        "ANTHROPIC_API_KEY": "",
        "ADE_ALLOW_MOCK_LLM": "true",
        "ADE_API_TOKENS": f"tester:{hashlib.sha256(TEST_TOKEN.encode()).hexdigest()}",
        "LOCAL_STORAGE_PATH": tempfile.mkdtemp(prefix="ade-test-"),
        "AWS_ACCESS_KEY_ID": "testing",
        "AWS_SECRET_ACCESS_KEY": "testing",
        "AWS_SESSION_TOKEN": "testing",
        "AWS_EC2_METADATA_DISABLED": "true",
        "GATE1_WEBHOOK_URL": "",
        "GATE2_WEBHOOK_URL": "",
        "GATE_SOW_WEBHOOK_URL": "",
        "GATE_HLR_WEBHOOK_URL": "",
    }
)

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
                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=AUTH) as ac:
                    yield ac
