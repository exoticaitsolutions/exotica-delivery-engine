"""
Requirements Agent endpoints.

POST /extract-requirements/{project_id}   — run Claude Haiku, return PRD
GET  /requirements/{project_id}           — retrieve stored PRD
POST /requirements/{project_id}/approve   — Gate 1: approve PRD
POST /requirements/{project_id}/edit      — update PRD with corrections
"""

import json
from fastapi import APIRouter, HTTPException, BackgroundTasks
from loguru import logger

from app.schemas.requirements import (
    ExtractResponse,
    RequirementsResponse,
    ApproveRequest,
    ApproveResponse,
    EditRequest,
)
from app.services.requirements_service import (
    extract_and_save,
    get_requirements,
    approve_requirements,
    edit_requirements,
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
async def approve_gate1(project_id: str, body: ApproveRequest, background_tasks: BackgroundTasks):
    """
    Gate 1: Approve the PRD. Saves requirements-approved.json.
    Optionally fires GATE1_WEBHOOK_URL if configured.
    """
    try:
        result = await approve_requirements(project_id, body.approved_by, background_tasks)
        return result
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Requirements not found for {project_id}.")


@router.post("/requirements/{project_id}/edit", response_model=RequirementsResponse)
async def edit_requirements_endpoint(project_id: str, body: EditRequest):
    """
    Update the PRD with manual corrections. Overwrites requirements.json.
    Use before approving if Claude output needs correction.
    """
    try:
        return await edit_requirements(project_id, body.requirements)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Requirements not found for {project_id}.")
