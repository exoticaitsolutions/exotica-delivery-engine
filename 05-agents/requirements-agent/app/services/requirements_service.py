"""
Requirements service — orchestrates extraction, storage, and Gate 1 approval.
"""

import datetime
import json

from fastapi import BackgroundTasks, HTTPException
from loguru import logger

from app.core.ade_common import json_sha256, require_matching_hash
from app.core.config import settings
from app.core.storage import read_file, write_file
from app.services.extractor_service import extract_requirements_from_transcript
from app.schemas.requirements import (
    ApproveRequest,
    ApproveResponse,
    ExtractResponse,
    RequirementsResponse,
    ResolveQuestionRequest,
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


APPROVAL_KEY = "{}/requirements-approved.json"


def _load_prd(project_id: str) -> tuple[dict, str]:
    prd = json.loads(read_file(f"{project_id}/requirements.json"))
    return prd, json_sha256(prd)


def _load_approval(project_id: str) -> dict | None:
    try:
        return json.loads(read_file(APPROVAL_KEY.format(project_id)))
    except FileNotFoundError:
        return None


def unresolved_open_questions(prd: dict) -> list[str]:
    """IDs of open questions with no answer and no explicitly accepted assumption."""
    return [
        str(question.get("id", f"#{index + 1}"))
        for index, question in enumerate(prd.get("open_questions") or [])
        if not isinstance(question, dict) or not question.get("resolution")
    ]


def _now() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat().replace("+00:00", "Z")


async def get_requirements(project_id: str) -> RequirementsResponse:
    """PRD, its hash (send it back when approving) and whether the approval is current."""
    prd, content_sha256 = _load_prd(project_id)
    approval = _load_approval(project_id)
    is_current = bool(approval) and approval.get("content_sha256") == content_sha256
    return RequirementsResponse(
        project_id=project_id,
        requirements=prd,
        content_sha256=content_sha256,
        approved=is_current,
        approval_stale=bool(approval) and not is_current,
        approved_by=approval.get("approved_by") if is_current else None,
        approved_at=approval.get("approved_at") if is_current else None,
        unresolved_open_questions=unresolved_open_questions(prd),
    )


async def approve_requirements(
    project_id: str,
    approved_by: str,
    request: ApproveRequest,
    background_tasks: BackgroundTasks,
) -> ApproveResponse:
    """
    Gate 1. Approves exactly the PRD the reviewer saw (by hash), and only once
    every open question is answered or its assumption explicitly accepted.
    approved_by comes from the caller's token, never from the request body.
    """
    prd, content_sha256 = _load_prd(project_id)
    require_matching_hash(request.content_sha256, content_sha256, "PRD")
    unresolved = unresolved_open_questions(prd)
    if unresolved:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "OPEN_QUESTIONS_UNRESOLVED",
                "message": "Answer each open question or accept its assumption first "
                "(POST /requirements/{project_id}/open-questions/{id}).",
                "open_questions": unresolved,
            },
        )

    approved_at = _now()
    approval_record = {
        "gate": "1",
        "project_id": project_id,
        "approved_by": approved_by,
        "approved_at": approved_at,
        "content_sha256": content_sha256,
        "notes": request.notes,
        "requirements_snapshot": prd,
    }
    write_file(APPROVAL_KEY.format(project_id), json.dumps(approval_record, indent=2))
    logger.info("[{}] Gate 1 APPROVED by {} (sha256 {})", project_id, approved_by, content_sha256)

    webhook_fired = False
    if settings.GATE1_WEBHOOK_URL:
        background_tasks.add_task(_fire_webhook, project_id, approved_by)
        webhook_fired = True

    return ApproveResponse(
        project_id=project_id,
        approved=True,
        approved_by=approved_by,
        approved_at=approved_at,
        content_sha256=content_sha256,
        webhook_fired=webhook_fired,
    )


async def edit_requirements(project_id: str, updated_prd: dict, edited_by: str) -> RequirementsResponse:
    """Overwrite requirements.json. Any earlier approval no longer matches and counts as stale."""
    _load_prd(project_id)
    write_file(f"{project_id}/requirements.json", json.dumps(updated_prd, indent=2))
    logger.info("[{}] Requirements edited by {}; approval needed again", project_id, edited_by)
    return await get_requirements(project_id)


async def resolve_open_question(
    project_id: str,
    question_id: str,
    resolution: ResolveQuestionRequest,
    resolved_by: str,
) -> RequirementsResponse:
    """Record an answer, or explicit acceptance of the assumption, for one open question."""
    prd, _ = _load_prd(project_id)
    question = next(
        (q for q in prd.get("open_questions") or [] if isinstance(q, dict) and q.get("id") == question_id),
        None,
    )
    if question is None:
        raise HTTPException(status_code=404, detail=f"Open question {question_id} not found.")
    question["resolution"] = {
        "answer": resolution.answer,
        "accepted_assumption": resolution.accept_assumption,
        "resolved_by": resolved_by,
        "resolved_at": _now(),
    }
    return await edit_requirements(project_id, prd, resolved_by)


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
