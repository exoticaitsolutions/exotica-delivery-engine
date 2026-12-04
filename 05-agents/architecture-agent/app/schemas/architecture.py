"""Pydantic schemas for architecture agent."""

from pydantic import BaseModel, ConfigDict, Field
from typing import Any, Optional


class GenerateArchitectureResponse(BaseModel):
    """Response from POST /generate-architecture/{project_id}."""
    project_id: str
    infra_spec: dict[str, Any]
    claude_md_storage_uri: str
    infra_spec_storage_uri: str
    blueprint_storage_uri: str
    llm_cost_usd: float | None  # None when the model has no known price
    tokens_used: int


class ArchitectureResponse(BaseModel):
    """Response from GET /architecture/{project_id}."""
    project_id: str
    infra_spec: dict[str, Any]
    claude_md_storage_uri: str
    content_sha256: str = Field(description="Send this back when approving.")
    artifact_sha256: dict[str, str]
    approved: bool = Field(description="True only if the approval matches the current artifacts.")
    approval_stale: bool = False
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None


class ApproveRequest(BaseModel):
    """Body for POST /architecture/{project_id}/approve. The approver comes from the token."""
    model_config = ConfigDict(extra="forbid")
    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$", description="From GET /architecture/{project_id}.")
    notes: Optional[str] = Field(default=None, max_length=2000)


class ApproveResponse(BaseModel):
    """Response from POST /architecture/{project_id}/approve."""
    project_id: str
    approved: bool
    approved_by: str
    approved_at: str
    content_sha256: str
    webhook_fired: bool
