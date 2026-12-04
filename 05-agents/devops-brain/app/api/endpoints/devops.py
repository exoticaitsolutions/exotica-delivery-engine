"""
DevOps Brain endpoints.

POST /deployment-decision/{project_id}  -- derive and save deployment decision
GET  /deployment-decision/{project_id}  -- retrieve stored decision
"""

from fastapi import APIRouter, HTTPException
from loguru import logger

from app.schemas.devops import DeploymentDecision
from app.services.devops_service import decide_and_save, get_decision

router = APIRouter()


@router.post("/deployment-decision/{project_id}", response_model=DeploymentDecision)
async def create_deployment_decision(project_id: str):
    """
    Derive deployment decision for project_id.
    Priority 1: reads architecture/infra-spec.json if present.
    Priority 2: derives from requirements.json project_type.
    Requires: at minimum requirements.json must exist (Gate 1 complete).
    """
    try:
        result = await decide_and_save(project_id)
        return result
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"No requirements or architecture found for project_id={project_id}.",
        )


@router.get("/deployment-decision/{project_id}", response_model=DeploymentDecision)
async def get_deployment_decision(project_id: str):
    """Return the stored deployment decision for a project_id."""
    try:
        return await get_decision(project_id)
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"No deployment decision found for project_id={project_id}. Run POST /deployment-decision first.",
        )
