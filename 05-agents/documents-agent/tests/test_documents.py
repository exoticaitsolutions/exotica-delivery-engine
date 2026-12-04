"""SOW/HLR: built from the approved PRD, approval bound to the reviewed document."""

import json
import uuid
from pathlib import Path

import pytest

from app.core.ade_common import json_sha256
from app.core.config import settings

PRD = {
    "project_name": "Orders",
    "client_name": "Acme",
    "summary": "Order API",
    "project_type": "python-api",
    "open_questions": [],
}


def seed(prd_current: dict | None = None) -> str:
    project_id = f"test-{uuid.uuid4().hex[:8]}"
    root = Path(settings.LOCAL_STORAGE_PATH) / project_id
    root.mkdir(parents=True)
    (root / "requirements.json").write_text(json.dumps(prd_current or PRD), encoding="utf-8")
    gate1 = {"gate": "1", "content_sha256": json_sha256(PRD), "requirements_snapshot": PRD}
    (root / "requirements-approved.json").write_text(json.dumps(gate1), encoding="utf-8")
    return project_id


@pytest.mark.parametrize("doc_type", ["sow", "hlr"])
def test_generate_then_approve_reviewed_version(client, doc_type):
    project_id = seed()
    assert client.post(f"/generate-{doc_type}/{project_id}").status_code == 200

    status = client.get(f"/{doc_type}/{project_id}").json()
    assert status["approved"] is False
    response = client.post(
        f"/{doc_type}/{project_id}/approve", json={"content_sha256": status["content_sha256"]}
    )
    assert response.status_code == 200
    assert response.json()["approved_by"] == "tester"
    assert client.get(f"/{doc_type}/{project_id}").json()["approved"] is True


def test_regenerated_document_needs_new_approval(client):
    project_id = seed()
    client.post(f"/generate-sow/{project_id}")
    first = client.get(f"/sow/{project_id}").json()["content_sha256"]
    client.post(f"/sow/{project_id}/approve", json={"content_sha256": first})

    content = Path(settings.LOCAL_STORAGE_PATH) / project_id / "documents" / "sow-content.json"
    content.write_text('{"edited": true}', encoding="utf-8")
    status = client.get(f"/sow/{project_id}").json()
    assert status["approved"] is False
    assert status["approval_stale"] is True

    stale = client.post(f"/sow/{project_id}/approve", json={"content_sha256": first})
    assert stale.status_code == 409


def test_prd_edited_after_gate1_blocks_generation(client):
    project_id = seed(prd_current={**PRD, "summary": "Edited after approval"})
    response = client.post(f"/generate-sow/{project_id}")
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "GATE1_STALE"


def test_requires_token(client):
    response = client.get("/sow/anything", headers={"Authorization": "Bearer wrong"})
    assert response.status_code == 401
