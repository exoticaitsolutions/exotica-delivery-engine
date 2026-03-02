"""Pytest fixtures for requirements agent tests."""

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
                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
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
