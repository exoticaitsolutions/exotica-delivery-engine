"""
Documents endpoints — SOW and HLR generation, retrieval, and approval.
"""

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from loguru import logger

from app.core.ade_common import require_user

from app.schemas.documents import (
    GenerateDocumentResponse,
    DocumentStatusResponse,
    ApproveRequest,
    ApproveResponse,
)
from app.services.documents_service import (
    generate_and_save,
    get_document_status,
    approve_document,
)

router = APIRouter()


# ── SOW ──────────────────────────────────────────────────────────────────────

@router.post("/generate-sow/{project_id}", response_model=GenerateDocumentResponse)
async def generate_sow(project_id: str):
    """
    Generate Statement of Work (SOW) for the project.
    Reads requirements-approved.json, calls Claude Haiku, saves sow.docx.
    """
    try:
        return await generate_and_save(project_id, "sow")
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"requirements-approved.json not found for {project_id}. Run Gate 1 approval first.",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("[{}] SOW generation failed: {}", project_id, e)
        raise HTTPException(status_code=500, detail=f"SOW generation failed: {e}")


@router.get("/sow/{project_id}", response_model=DocumentStatusResponse)
async def get_sow(project_id: str):
    """Return SOW storage URI and approval status."""
    try:
        return await get_document_status(project_id, "sow")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"SOW not found for {project_id}. Generate it first.")


@router.post("/sow/{project_id}/approve", response_model=ApproveResponse)
async def approve_sow(
    project_id: str,
    body: ApproveRequest,
    background_tasks: BackgroundTasks,
    user: str = Depends(require_user),
):
    """Approve the SOW version whose hash is in the body. Approver = token owner."""
    try:
        return await approve_document(project_id, "sow", user, body, background_tasks)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"SOW not found for {project_id}. Generate it first.")


# ── HLR ──────────────────────────────────────────────────────────────────────

@router.post("/generate-hlr/{project_id}", response_model=GenerateDocumentResponse)
async def generate_hlr(project_id: str):
    """
    Generate High Level Response (HLR) for the project.
    Reads requirements-approved.json, calls Claude Haiku, saves hlr.docx.
    """
    try:
        return await generate_and_save(project_id, "hlr")
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"requirements-approved.json not found for {project_id}. Run Gate 1 approval first.",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("[{}] HLR generation failed: {}", project_id, e)
        raise HTTPException(status_code=500, detail=f"HLR generation failed: {e}")


@router.get("/hlr/{project_id}", response_model=DocumentStatusResponse)
async def get_hlr(project_id: str):
    """Return HLR storage URI and approval status."""
    try:
        return await get_document_status(project_id, "hlr")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"HLR not found for {project_id}. Generate it first.")


@router.post("/hlr/{project_id}/approve", response_model=ApproveResponse)
async def approve_hlr(
    project_id: str,
    body: ApproveRequest,
    background_tasks: BackgroundTasks,
    user: str = Depends(require_user),
):
    """Approve the HLR version whose hash is in the body. Approver = token owner."""
    try:
        return await approve_document(project_id, "hlr", user, body, background_tasks)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"HLR not found for {project_id}. Generate it first.")
