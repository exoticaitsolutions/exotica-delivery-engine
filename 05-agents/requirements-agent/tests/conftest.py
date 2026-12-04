"""Pytest fixtures for requirements agent tests."""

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
import json
from pathlib import Path
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch

from app.main import app


@pytest_asyncio.fixture
async def client(tmp_path):
    """Test client with local storage."""
    with patch("app.core.config.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
        with patch("app.core.storage.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
            with patch("app.services.requirements_service.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=AUTH) as ac:
                    yield ac


@pytest_asyncio.fixture
async def seeded_project(tmp_path):
    """Create a project with transcript.md and metadata.json in tmp storage."""
    project_id = "2026-03-01-test0001"
    project_dir = tmp_path / project_id
    project_dir.mkdir(parents=True)

    transcript = """## Meeting Details
- Date: 2026-03-01
- Attendees: Rohit, Alice
- Meeting type: Discovery call

## Context
Client wants a customer portal API for managing orders.

## Requirements Identified
- REST API for order management
- User authentication via JWT
- PostgreSQL database for orders

## Decisions Made
1. Use FastAPI framework
2. Deploy on AWS ECS Fargate
"""
    (project_dir / "transcript.md").write_text(transcript)
    (project_dir / "metadata.json").write_text(json.dumps({
        "project_id": project_id,
        "input_type": "mom_upload",
        "word_count": 80,
        "created_at": "2026-03-01T10:00:00Z",
        "storage_uri": str(project_dir / "transcript.md"),
    }))

    return project_id, tmp_path
