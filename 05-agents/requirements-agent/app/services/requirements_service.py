"""
Requirements service — orchestrates extraction, storage, and Gate 1 approval.
"""

import json
import datetime
from loguru import logger
from fastapi import BackgroundTasks

from app.core.config import settings
from app.core.storage import read_file, write_file
from app.services.extractor_service import extract_requirements_from_transcript
from app.schemas.requirements import (
    ExtractResponse,
    RequirementsResponse,
    ApproveResponse,
)


async def extract_and_save(project_id: str) -> ExtractResponse:
    """
    Load transcript, extract PRD via Claude, save to storage.
    """
    # Load transcript from storage (written by meeting-processor)
    transcript_bytes = read_file(f"{project_id}/transcript.md")
    transcript = transcript_bytes.decode("utf-8")

    # Load metadata to get input_type
    try:
        metadata_bytes = read_file(f"{project_id}/metadata.json")
        metadata = json.loads(metadata_bytes)
        input_type = metadata.get("input_type", "mom_upload")
    except Exception:
        input_type = "mom_upload"

    # Call Claude Haiku
    prd_dict, llm_log = extract_requirements_from_transcript(transcript, project_id, input_type)

    # Save requirements.json
    req_key = f"{project_id}/requirements.json"
    storage_uri = write_file(req_key, json.dumps(prd_dict, indent=2))

    # Append LLM log
    if llm_log:
        log_entry = json.dumps(llm_log) + "\n"
        try:
            existing = read_file(f"{project_id}/llm-calls.jsonl").decode("utf-8")
            write_file(f"{project_id}/llm-calls.jsonl", existing + log_entry)
        except FileNotFoundError:
            write_file(f"{project_id}/llm-calls.jsonl", log_entry)

    logger.info(f"[{project_id}] Requirements saved to {storage_uri}")

    return ExtractResponse(
        project_id=project_id,
        requirements=prd_dict,
        llm_cost_usd=llm_log.get("cost_usd", 0.0),
        tokens_used=llm_log.get("tokens_in", 0) + llm_log.get("tokens_out", 0),
        storage_uri=storage_uri,
    )


async def get_requirements(project_id: str) -> RequirementsResponse:
    """Load and return PRD JSON for a project_id."""
    req_bytes = read_file(f"{project_id}/requirements.json")
    prd = json.loads(req_bytes)

    # Check if approved
    approved = False
    approved_by = None
    approved_at = None
    try:
        approved_bytes = read_file(f"{project_id}/requirements-approved.json")
        approved_data = json.loads(approved_bytes)
        approved = True
        approved_by = approved_data.get("approved_by")
        approved_at = approved_data.get("approved_at")
    except FileNotFoundError:
        pass

    return RequirementsResponse(
        project_id=project_id,
        requirements=prd,
        approved=approved,
        approved_by=approved_by,
        approved_at=approved_at,
    )


async def approve_requirements(
    project_id: str,
    approved_by: str,
    background_tasks: BackgroundTasks,
) -> ApproveResponse:
    """
    Gate 1: Mark requirements as approved.
    Saves requirements-approved.json and optionally fires N8N webhook.
    """
    # Verify requirements exist
    req_bytes = read_file(f"{project_id}/requirements.json")
    prd = json.loads(req_bytes)

    approved_at = datetime.datetime.utcnow().isoformat() + "Z"

    approval_record = {
        "project_id": project_id,
        "approved_by": approved_by,
        "approved_at": approved_at,
        "requirements_snapshot": prd,
    }

    write_file(f"{project_id}/requirements-approved.json", json.dumps(approval_record, indent=2))
    logger.info(f"[{project_id}] Gate 1 APPROVED by {approved_by} at {approved_at}")

    # Fire webhook in background
    webhook_fired = False
    if settings.GATE1_WEBHOOK_URL:
        background_tasks.add_task(_fire_webhook, project_id, approved_by)
        webhook_fired = True

    return ApproveResponse(
        project_id=project_id,
        approved=True,
        approved_by=approved_by,
        approved_at=approved_at,
        webhook_fired=webhook_fired,
    )


async def edit_requirements(project_id: str, updated_prd: dict) -> RequirementsResponse:
    """Overwrite requirements.json with manually corrected PRD."""
    # Verify existing requirements
    read_file(f"{project_id}/requirements.json")

    write_file(f"{project_id}/requirements.json", json.dumps(updated_prd, indent=2))
    logger.info(f"[{project_id}] Requirements updated manually")

    return RequirementsResponse(
        project_id=project_id,
        requirements=updated_prd,
        approved=False,
    )


async def _fire_webhook(project_id: str, approved_by: str):
    """Fire Gate 1 N8N webhook in background."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                settings.GATE1_WEBHOOK_URL,
                json={"project_id": project_id, "gate": "1", "approved_by": approved_by},
            )
        logger.info(f"[{project_id}] Gate 1 webhook fired: {settings.GATE1_WEBHOOK_URL}")
    except Exception as e:
        logger.error(f"[{project_id}] Webhook failed: {e}")
