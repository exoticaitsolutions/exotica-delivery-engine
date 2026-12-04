"""
Architecture Agent endpoints.

POST /generate-architecture/{project_id}  -- run Claude Sonnet, save artifacts
GET  /architecture/{project_id}           -- retrieve stored architecture
POST /architecture/{project_id}/approve   -- Gate 2: approve architecture
"""

import json
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from loguru import logger

from app.core.ade_common import require_user

from app.schemas.architecture import (
    GenerateArchitectureResponse,
    ArchitectureResponse,
    ApproveRequest,
    ApproveResponse,
)
from app.services.architecture_service import (
    generate_and_save,
    get_architecture,
    approve_architecture,
)
from app.services.response_parser import ParseError

router = APIRouter()


@router.post("/generate-architecture/{project_id}", response_model=GenerateArchitectureResponse)
async def generate_architecture(project_id: str):
    """
    Run Claude Sonnet on the approved PRD for project_id.
    Saves CLAUDE.md, infra-spec.json, blueprint.md to storage.
    Requires: requirements-agent has approved project_id (Gate 1 complete).
    """
    try:
        result = await generate_and_save(project_id)
        return result
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"Approved requirements not found for project_id={project_id}. Complete Gate 1 first.",
        )
    except ParseError as e:
        raise HTTPException(
            status_code=422,
            detail=f"Failed to parse Claude response: {e}",
        )


@router.get("/architecture/{project_id}", response_model=ArchitectureResponse)
async def get_architecture_endpoint(project_id: str):
    """Return the stored architecture artifacts for a project_id."""
    try:
        return await get_architecture(project_id)
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"Architecture not found for project_id={project_id}. Run /generate-architecture first.",
        )


@router.post("/architecture/{project_id}/approve", response_model=ApproveResponse)
async def approve_gate2(
    project_id: str,
    body: ApproveRequest,
    background_tasks: BackgroundTasks,
    user: str = Depends(require_user),
):
    """
    Gate 2: approve the artifacts whose hash is in the body (from GET). 409 if
    they changed since, or if the PRD is no longer approved. Approver = token owner.
    """
    try:
        result = await approve_architecture(project_id, user, body, background_tasks)
        return result
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"Architecture not found for {project_id}. Run /generate-architecture first.",
        )
