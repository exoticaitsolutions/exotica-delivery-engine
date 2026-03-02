"""Tests for POST /process-meeting endpoint."""
import pytest
import io
from httpx import AsyncClient
from unittest.mock import patch


@pytest.mark.asyncio
async def test_process_meeting_text(client: AsyncClient):
    """POST with transcript_text returns project_id and clean_transcript."""
    with patch("app.services.meeting_service.clean_transcript") as mock_clean:
        mock_clean.return_value = ("## Meeting Details\nDate: 2026-03-01\n\n## Discussion Points\n- API design", {})
        response = await client.post(
            "/process-meeting",
            data={"transcript_text": "This is a meeting about building a FastAPI service. Rohit and Alice discussed the architecture. Decision was made to use PostgreSQL."}
        )
    assert response.status_code == 200
    data = response.json()
    assert "project_id" in data
    assert data["input_type"] == "mom_upload"
    assert data["word_count"] > 0
    assert "clean_transcript" in data


@pytest.mark.asyncio
async def test_process_meeting_file_txt(client: AsyncClient):
    """POST with txt file upload returns valid response."""
    with patch("app.services.meeting_service.clean_transcript") as mock_clean:
        mock_clean.return_value = ("## Meeting Details\nDate: 2026-03-01", {})
        txt_content = b"Meeting on March 1 2026. Attendees: Rohit, Alice. We discussed building a client portal API. Decided to use FastAPI and PostgreSQL."
        response = await client.post(
            "/process-meeting",
            files={"mom_file": ("meeting.txt", io.BytesIO(txt_content), "text/plain")},
        )
    assert response.status_code == 200
    data = response.json()
    assert data["input_type"] == "mom_upload"
    assert "project_id" in data


@pytest.mark.asyncio
async def test_missing_input_returns_400(client: AsyncClient):
    """POST with no file and no text returns 400."""
    response = await client.post("/process-meeting")
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_both_inputs_returns_400(client: AsyncClient):
    """POST with both mom_file and transcript_text returns 400."""
    response = await client.post(
        "/process-meeting",
        data={"transcript_text": "some text"},
        files={"mom_file": ("meeting.txt", io.BytesIO(b"file content"), "text/plain")},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_text_too_short_returns_422(client: AsyncClient):
    """POST with very short transcript_text returns 422."""
    response = await client.post(
        "/process-meeting",
        data={"transcript_text": "too short"}
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_status_endpoint_not_found(client: AsyncClient):
    """GET /process-meeting/nonexistent-id/status returns 404."""
    response = await client.get("/process-meeting/nonexistent-2026-01-01-abc12345/status")
    assert response.status_code == 404
