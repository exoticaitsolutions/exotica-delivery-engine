"""
Requirements Agent endpoints.

POST /extract-requirements/{project_id}   — run Claude Haiku, return PRD
GET  /requirements/{project_id}           — retrieve stored PRD
POST /requirements/{project_id}/approve   — Gate 1: approve PRD
POST /requirements/{project_id}/edit      — update PRD with corrections
POST /requirements/{project_id}/open-questions/{id} — answer or accept assumption
All need an ADE API token (see app/core/ade_common.py).
"""

import json
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from loguru import logger

from app.core.ade_common import require_user

from app.schemas.requirements import (
    ExtractResponse,
    RequirementsResponse,
    ApproveRequest,
    ApproveResponse,
    EditRequest,
    ResolveQuestionRequest,
)
from app.services.requirements_service import (
    extract_and_save,
    get_requirements,
    approve_requirements,
    edit_requirements,
    resolve_open_question,
)

router = APIRouter()


@router.post("/extract-requirements/{project_id}", response_model=ExtractResponse)
async def extract_requirements(project_id: str):
    """
    Run Claude Haiku on the stored transcript for project_id.
    Saves requirements.json to storage. Returns PRD JSON.
    Requires: meeting-processor has already processed project_id.
    """
    try:
        result = await extract_and_save(project_id)
        return result
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"Transcript not found for project_id={project_id}. Run meeting-processor first.",
        )


@router.get("/requirements/{project_id}", response_model=RequirementsResponse)
async def get_requirements_endpoint(project_id: str):
    """Return the stored PRD JSON for a project_id."""
    try:
        return await get_requirements(project_id)
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"Requirements not found for project_id={project_id}. Run /extract-requirements first.",
        )


@router.post("/requirements/{project_id}/approve", response_model=ApproveResponse)
async def approve_gate1(
    project_id: str,
    body: ApproveRequest,
    background_tasks: BackgroundTasks,
    user: str = Depends(require_user),
):
    """
    Gate 1: approve the PRD whose hash is in the body (from GET). 409 if the PRD
    changed since, or if open questions are unresolved. Approver = token owner.
    """
    try:
        return await approve_requirements(project_id, user, body, background_tasks)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Requirements not found for {project_id}.")


@router.post("/requirements/{project_id}/edit", response_model=RequirementsResponse)
async def edit_requirements_endpoint(
    project_id: str, body: EditRequest, user: str = Depends(require_user)
):
    """Replace the PRD with corrections. Any earlier approval becomes stale."""
    try:
        return await edit_requirements(project_id, body.requirements, user)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Requirements not found for {project_id}.")


@router.post(
    "/requirements/{project_id}/open-questions/{question_id}",
    response_model=RequirementsResponse,
)
async def resolve_open_question_endpoint(
    project_id: str,
    question_id: str,
    body: ResolveQuestionRequest,
    user: str = Depends(require_user),
):
    """Answer an open question or accept its assumption. Any earlier approval becomes stale."""
    try:
        return await resolve_open_question(project_id, question_id, body, user)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Requirements not found for {project_id}.")
