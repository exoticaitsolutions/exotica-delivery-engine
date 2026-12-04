"""Gate 1: token auth, approval bound to the reviewed PRD, open questions, LLM guards."""

import copy
import json
import uuid
from pathlib import Path
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.main import app
from tests.conftest import AUTH
from tests.test_requirements import MOCK_PRD

OPEN_QUESTION = {
    "id": "OQ-001",
    "question": "Who can cancel an order?",
    "impact": "Blocks the cancel endpoint",
    "assumption_if_not_answered": "Only admins can cancel",
}


def seed(prd: dict) -> str:
    project_id = f"test-{uuid.uuid4().hex[:8]}"
    folder = Path(settings.LOCAL_STORAGE_PATH) / project_id
    folder.mkdir(parents=True)
    (folder / "requirements.json").write_text(json.dumps(prd), encoding="utf-8")
    return project_id


def prd_with_question() -> dict:
    prd = copy.deepcopy(MOCK_PRD)
    prd["open_questions"] = [dict(OPEN_QUESTION)]
    return prd


async def current_hash(client: AsyncClient, project_id: str) -> str:
    response = await client.get(f"/requirements/{project_id}")
    assert response.status_code == 200
    return response.json()["content_sha256"]


async def test_rejects_missing_and_unknown_tokens():
    project_id = seed(MOCK_PRD)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as anonymous:
        assert (await anonymous.get(f"/requirements/{project_id}")).status_code == 401
        wrong = {"Authorization": "Bearer not-a-real-token"}
        assert (await anonymous.get(f"/requirements/{project_id}", headers=wrong)).status_code == 401
        assert (await anonymous.get("/health")).status_code == 200


async def test_fails_closed_when_no_tokens_configured(client: AsyncClient):
    with patch.object(settings, "ADE_API_TOKENS", ""):
        response = await client.get("/requirements/anything")
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "AUTH_NOT_CONFIGURED"


async def test_approves_reviewed_prd_as_token_owner(client: AsyncClient):
    project_id = seed(MOCK_PRD)
    reviewed = await current_hash(client, project_id)

    response = await client.post(
        f"/requirements/{project_id}/approve", json={"content_sha256": reviewed, "notes": "ok"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["approved_by"] == "tester"
    assert body["content_sha256"] == reviewed

    status = (await client.get(f"/requirements/{project_id}")).json()
    assert status["approved"] is True
    assert status["approval_stale"] is False


async def test_body_cannot_name_the_approver(client: AsyncClient):
    project_id = seed(MOCK_PRD)
    reviewed = await current_hash(client, project_id)
    response = await client.post(
        f"/requirements/{project_id}/approve",
        json={"content_sha256": reviewed, "approved_by": "someone-else"},
    )
    assert response.status_code == 422


async def test_refuses_approval_of_changed_prd(client: AsyncClient):
    project_id = seed(MOCK_PRD)
    reviewed = await current_hash(client, project_id)
    edited = copy.deepcopy(MOCK_PRD)
    edited["summary"] = "Changed after review"
    assert (await client.post(f"/requirements/{project_id}/edit", json={"requirements": edited})).status_code == 200

    response = await client.post(f"/requirements/{project_id}/approve", json={"content_sha256": reviewed})
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "CONTENT_CHANGED"


async def test_edit_after_approval_makes_it_stale(client: AsyncClient):
    project_id = seed(MOCK_PRD)
    reviewed = await current_hash(client, project_id)
    await client.post(f"/requirements/{project_id}/approve", json={"content_sha256": reviewed})

    edited = copy.deepcopy(MOCK_PRD)
    edited["summary"] = "Edited after approval"
    status = (await client.post(f"/requirements/{project_id}/edit", json={"requirements": edited})).json()
    assert status["approved"] is False
    assert status["approval_stale"] is True


async def test_open_questions_block_approval_until_resolved(client: AsyncClient):
    project_id = seed(prd_with_question())
    reviewed = await current_hash(client, project_id)

    blocked = await client.post(f"/requirements/{project_id}/approve", json={"content_sha256": reviewed})
    assert blocked.status_code == 409
    assert blocked.json()["detail"]["open_questions"] == ["OQ-001"]

    resolved = await client.post(
        f"/requirements/{project_id}/open-questions/OQ-001", json={"accept_assumption": True}
    )
    assert resolved.status_code == 200
    assert resolved.json()["unresolved_open_questions"] == []
    resolution = resolved.json()["requirements"]["open_questions"][0]["resolution"]
    assert resolution["accepted_assumption"] is True
    assert resolution["resolved_by"] == "tester"

    approved = await client.post(
        f"/requirements/{project_id}/approve",
        json={"content_sha256": resolved.json()["content_sha256"]},
    )
    assert approved.status_code == 200


@pytest.mark.parametrize(
    "body",
    [{}, {"answer": "Admins", "accept_assumption": True}, {"answer": ""}],
)
async def test_resolution_needs_exactly_one_of_answer_or_acceptance(client: AsyncClient, body):
    project_id = seed(prd_with_question())
    response = await client.post(f"/requirements/{project_id}/open-questions/OQ-001", json=body)
    assert response.status_code == 422


async def test_unknown_open_question_is_404(client: AsyncClient):
    project_id = seed(prd_with_question())
    response = await client.post(
        f"/requirements/{project_id}/open-questions/OQ-999", json={"answer": "x"}
    )
    assert response.status_code == 404


async def test_no_api_key_fails_unless_mock_allowed(client: AsyncClient, seeded_project):
    project_id, tmp_path = seeded_project
    with (
        patch.object(settings, "LOCAL_STORAGE_PATH", str(tmp_path)),
        patch.object(settings, "ADE_ALLOW_MOCK_LLM", False),
    ):
        response = await client.post(f"/extract-requirements/{project_id}")
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "LLM_OUTPUT_UNUSABLE"
