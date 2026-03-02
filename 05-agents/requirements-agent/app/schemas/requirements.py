"""Pydantic schemas for requirements agent."""

from pydantic import BaseModel
from typing import Any, Optional


class ExtractResponse(BaseModel):
    """Response from POST /extract-requirements/{project_id}."""
    project_id: str
    requirements: dict[str, Any]
    llm_cost_usd: float
    tokens_used: int
    storage_uri: str


class RequirementsResponse(BaseModel):
    """Response from GET /requirements/{project_id}."""
    project_id: str
    requirements: dict[str, Any]
    approved: bool
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None


class ApproveRequest(BaseModel):
    """Request body for POST /requirements/{project_id}/approve."""
    approved_by: str = "Rohitash"
    notes: Optional[str] = None


class ApproveResponse(BaseModel):
    """Response from POST /requirements/{project_id}/approve."""
    project_id: str
    approved: bool
    approved_by: str
    approved_at: str
    webhook_fired: bool


class EditRequest(BaseModel):
    """Request body for POST /requirements/{project_id}/edit."""
    requirements: dict[str, Any]
