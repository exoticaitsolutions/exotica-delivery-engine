"""Tests for requirements endpoints."""
import pytest
import json
from pathlib import Path
from httpx import AsyncClient
from unittest.mock import patch, AsyncMock


MOCK_PRD = {
    "project_id": "2026-03-01-test0001",
    "extracted_at": "2026-03-01T10:00:00Z",
    "input_type": "mom_upload",
    "project_name": "Customer Order Portal",
    "client_name": "Acme Corp",
    "summary": "A REST API for order management. Used by customers to track orders. Solves slow order processing.",
    "project_type": "python-api",
    "project_type_confidence": "high",
    "project_type_reasoning": "REST API with PostgreSQL.",
    "user_stories": [{"role": "customer", "action": "view orders", "benefit": "track status", "priority": "must-have"}],
    "functional_requirements": [{"id": "FR-001", "description": "GET /orders returns all orders for user", "priority": "must-have", "source": "Rohit said..."}],
    "integrations": [],
    "data_entities": [{"name": "Order", "description": "Customer order", "key_fields": ["id", "status"], "relationships": []}],
    "non_functional_requirements": {"expected_users": "100", "expected_requests_per_day": "100-10K", "data_sensitivity": "internal", "uptime_requirement": "99%", "latency_requirement": "<500ms", "geography": "Canada"},
    "compute_recommendation": {"recommended": "fargate-service", "reasoning": "Always-on API.", "estimated_monthly_cost_usd": {"low": 40, "high": 80, "currency": "USD"}},
    "tech_stack_hints": {"language": "python", "framework": "fastapi", "database": "postgresql", "queue": "none", "special_libs": []},
    "open_questions": [],
    "risk_flags": [],
    "out_of_scope": ["Mobile app", "Email notifications"],
    "estimated_complexity": "medium",
    "complexity_reasoning": "Standard REST API with auth and DB."
}


@pytest.mark.asyncio
async def test_extract_requirements(client: AsyncClient, seeded_project):
    """POST /extract-requirements returns PRD for seeded project."""
    project_id, tmp_path = seeded_project

    with patch("app.core.config.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
        with patch("app.core.storage.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
            with patch("app.services.requirements_service.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
                with patch("app.services.extractor_service.extract_requirements_from_transcript") as mock_extract:
                    mock_extract.return_value = (MOCK_PRD, {"cost_usd": 0.001, "tokens_in": 500, "tokens_out": 200})
                    response = await client.post(f"/extract-requirements/{project_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["project_id"] == project_id
    assert "requirements" in data
    assert data["requirements"]["project_type"] == "python-api"


@pytest.mark.asyncio
async def test_extract_requires_transcript(client: AsyncClient):
    """POST /extract-requirements returns 404 if transcript not found."""
    response = await client.post("/extract-requirements/nonexistent-project-id")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_requirements_not_found(client: AsyncClient):
    """GET /requirements returns 404 if project not found."""
    response = await client.get("/requirements/nonexistent-project")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_approve_gate1(client: AsyncClient, seeded_project):
    """POST /requirements/{id}/approve saves approved file and returns confirmation."""
    project_id, tmp_path = seeded_project

    # Pre-seed requirements.json
    req_path = tmp_path / project_id / "requirements.json"
    req_path.write_text(json.dumps(MOCK_PRD))

    with patch("app.core.config.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
        with patch("app.core.storage.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
            with patch("app.services.requirements_service.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
                with patch("app.services.requirements_service.settings.GATE1_WEBHOOK_URL", None):
                    response = await client.post(
                        f"/requirements/{project_id}/approve",
                        json={"approved_by": "Rohitash", "notes": "Looks good"}
                    )

    assert response.status_code == 200
    data = response.json()
    assert data["approved"] is True
    assert data["approved_by"] == "Rohitash"
    assert "approved_at" in data
    assert data["webhook_fired"] is False

    # Verify file was written
    approved_file = tmp_path / project_id / "requirements-approved.json"
    assert approved_file.exists()


@pytest.mark.asyncio
async def test_edit_requirements(client: AsyncClient, seeded_project):
    """POST /requirements/{id}/edit updates the PRD."""
    project_id, tmp_path = seeded_project

    req_path = tmp_path / project_id / "requirements.json"
    req_path.write_text(json.dumps(MOCK_PRD))

    updated_prd = dict(MOCK_PRD)
    updated_prd["project_name"] = "Updated Name After Edit"

    with patch("app.core.config.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
        with patch("app.core.storage.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
            with patch("app.services.requirements_service.settings.LOCAL_STORAGE_PATH", str(tmp_path)):
                response = await client.post(
                    f"/requirements/{project_id}/edit",
                    json={"requirements": updated_prd}
                )

    assert response.status_code == 200
    data = response.json()
    assert data["requirements"]["project_name"] == "Updated Name After Edit"
    assert data["approved"] is False
