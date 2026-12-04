"""
Documents service — orchestrates PRD reading, Claude call, docx generation, and storage.
"""

import json
import datetime
from loguru import logger

from app.core.ade_common import json_sha256, load_approved_prd, require_matching_hash, sha256_hex
from app.core.config import settings
from app.core.storage import read_file, write_file
from app.schemas.documents import (
    GenerateDocumentResponse,
    DocumentStatusResponse,
    ApproveRequest,
    ApproveResponse,
)
from app.services.claude_service import generate_document_content
from app.services.docx_service import build_docx


async def generate_and_save(project_id: str, doc_type: str) -> GenerateDocumentResponse:
    """
    Generate SOW or HLR document for a project.

    Args:
        project_id: ADE project identifier. requirements-approved.json must exist.
        doc_type: "sow" or "hlr".

    Returns:
        GenerateDocumentResponse with storage URIs and cost data.

    Raises:
        FileNotFoundError: If requirements-approved.json not found.
    """
    # 1. Load the PRD exactly as approved at Gate 1
    prd, _ = load_approved_prd(read_file, project_id)

    logger.info("[{}] Generating {} document", project_id, doc_type.upper())

    # 2. Call Claude Haiku to generate structured content
    content, llm_log = generate_document_content(prd, project_id, doc_type)

    # 3. Build .docx from content
    docx_bytes = build_docx(content, doc_type, project_id)

    # 4. Save artifacts
    content_uri = write_file(
        f"{project_id}/documents/{doc_type}-content.json",
        json.dumps(content, indent=2),
    )
    docx_uri = write_file(
        f"{project_id}/documents/{doc_type}.docx",
        docx_bytes,
    )

    # 5. Append to llm-calls.jsonl (skip if mock)
    if llm_log:
        log_entry = json.dumps(llm_log) + "\n"
        try:
            existing = read_file(f"{project_id}/llm-calls.jsonl").decode("utf-8")
            write_file(f"{project_id}/llm-calls.jsonl", existing + log_entry)
        except FileNotFoundError:
            write_file(f"{project_id}/llm-calls.jsonl", log_entry)

    logger.info("[{}] {} document saved: {}", project_id, doc_type.upper(), docx_uri)

    return GenerateDocumentResponse(
        project_id=project_id,
        document_type=doc_type,
        storage_uri=docx_uri,
        content_uri=content_uri,
        llm_cost_usd=llm_log.get("cost_usd", 0.0),
        tokens_used=llm_log.get("tokens_in", 0) + llm_log.get("tokens_out", 0),
    )


async def get_document_status(project_id: str, doc_type: str) -> DocumentStatusResponse:
    """
    Load and return document status for a project.

    Raises:
        FileNotFoundError: If .docx not found.
    """
    # Verify .docx exists (raises FileNotFoundError if not)
    read_file(f"{project_id}/documents/{doc_type}.docx")

    # Build storage URI
    if settings.LOCAL_STORAGE_PATH:
        storage_uri = f"{settings.LOCAL_STORAGE_PATH}/{project_id}/documents/{doc_type}.docx"
    else:
        storage_uri = f"s3://{settings.S3_BUCKET}/{project_id}/documents/{doc_type}.docx"

    content_sha256 = _document_sha256(project_id, doc_type)
    try:
        approval = json.loads(read_file(f"{project_id}/documents/{doc_type}-approved.json"))
    except FileNotFoundError:
        approval = None
    is_current = bool(approval) and approval.get("content_sha256") == content_sha256

    return DocumentStatusResponse(
        project_id=project_id,
        document_type=doc_type,
        storage_uri=storage_uri,
        content_sha256=content_sha256,
        approved=is_current,
        approval_stale=bool(approval) and not is_current,
        approved_by=approval.get("approved_by") if is_current else None,
        approved_at=approval.get("approved_at") if is_current else None,
    )


def _document_sha256(project_id: str, doc_type: str) -> str:
    """Hash of what the reviewer reads: the .docx and the content it was built from."""
    files = {}
    for name in (f"{doc_type}.docx", f"{doc_type}-content.json"):
        try:
            files[name] = sha256_hex(read_file(f"{project_id}/documents/{name}"))
        except FileNotFoundError:
            files[name] = None
    return json_sha256(files)


async def approve_document(
    project_id: str,
    doc_type: str,
    approved_by: str,
    request: ApproveRequest,
    background_tasks,
) -> ApproveResponse:
    """
    Approve a SOW or HLR document.
    Saves {doc_type}-approved.json and optionally fires webhook.

    Raises:
        FileNotFoundError: If .docx not found.
    """
    # Verify the document exists, and that the reviewer saw exactly this version
    read_file(f"{project_id}/documents/{doc_type}.docx")
    content_sha256 = _document_sha256(project_id, doc_type)
    require_matching_hash(request.content_sha256, content_sha256, doc_type.upper())

    # Load content snapshot
    try:
        content_bytes = read_file(f"{project_id}/documents/{doc_type}-content.json")
        content_snapshot = json.loads(content_bytes)
    except FileNotFoundError:
        content_snapshot = {}

    approved_at = datetime.datetime.now(datetime.UTC).isoformat().replace("+00:00", "Z")

    approval_record = {
        "project_id": project_id,
        "document_type": doc_type,
        "approved_by": approved_by,
        "approved_at": approved_at,
        "content_sha256": content_sha256,
        "notes": request.notes,
        "content_snapshot": content_snapshot,
    }
    write_file(
        f"{project_id}/documents/{doc_type}-approved.json",
        json.dumps(approval_record, indent=2),
    )
    logger.info("[{}] {} APPROVED by {} at {}", project_id, doc_type.upper(), approved_by, approved_at)

    webhook_fired = False
    webhook_url = (
        settings.GATE_SOW_WEBHOOK_URL if doc_type == "sow" else settings.GATE_HLR_WEBHOOK_URL
    )
    if webhook_url:
        background_tasks.add_task(_fire_webhook, project_id, doc_type, approved_by, webhook_url)
        webhook_fired = True

    return ApproveResponse(
        project_id=project_id,
        document_type=doc_type,
        approved=True,
        approved_by=approved_by,
        approved_at=approved_at,
        content_sha256=content_sha256,
        webhook_fired=webhook_fired,
    )


async def _fire_webhook(project_id: str, doc_type: str, approved_by: str, webhook_url: str):
    """Fire approval webhook in background."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                webhook_url,
                json={"project_id": project_id, "document_type": doc_type, "approved_by": approved_by},
            )
        logger.info("[{}] {} approval webhook fired: {}", project_id, doc_type.upper(), webhook_url)
    except Exception as e:
        logger.error("[{}] {} approval webhook failed: {}", project_id, doc_type.upper(), e)
