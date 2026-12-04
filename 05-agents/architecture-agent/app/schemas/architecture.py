"""Pydantic schemas for architecture agent."""

from pydantic import BaseModel
from typing import Any, Optional


class GenerateArchitectureResponse(BaseModel):
    """Response from POST /generate-architecture/{project_id}."""
    project_id: str
    infra_spec: dict[str, Any]
    claude_md_storage_uri: str
    infra_spec_storage_uri: str
    blueprint_storage_uri: str
    llm_cost_usd: float
    tokens_used: int


class ArchitectureResponse(BaseModel):
    """Response from GET /architecture/{project_id}."""
    project_id: str
    infra_spec: dict[str, Any]
    claude_md_storage_uri: str
    approved: bool
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None


class ApproveRequest(BaseModel):
    """Body for POST /architecture/{project_id}/approve."""
    approved_by: str = "Rohitash"
    notes: Optional[str] = None


class ApproveResponse(BaseModel):
    """Response from POST /architecture/{project_id}/approve."""
    project_id: str
    approved: bool
    approved_by: str
    approved_at: str
    webhook_fired: bool
