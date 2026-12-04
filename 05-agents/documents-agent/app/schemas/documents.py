"""Pydantic schemas for the Documents Agent."""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional


class GenerateDocumentResponse(BaseModel):
    """Response from POST /generate-sow/{project_id} or /generate-hlr/{project_id}."""
    project_id: str
    document_type: str          # "sow" | "hlr"
    storage_uri: str            # path/URI to the .docx file
    content_uri: str            # path/URI to the -content.json (Claude's raw output)
    llm_cost_usd: float | None  # None when the model has no known price
    tokens_used: int


class DocumentStatusResponse(BaseModel):
    """Response from GET /sow/{project_id} or /hlr/{project_id}."""
    project_id: str
    document_type: str
    storage_uri: str
    content_sha256: str = Field(description="Send this back when approving.")
    approved: bool = Field(description="True only if the approval matches the current document.")
    approval_stale: bool = False
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None


class ApproveRequest(BaseModel):
    """Body for approval endpoints. The approver comes from the token."""
    model_config = ConfigDict(extra="forbid")
    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$", description="From the GET endpoint.")
    notes: Optional[str] = Field(default=None, max_length=2000)


class ApproveResponse(BaseModel):
    """Response from POST /sow/{project_id}/approve or /hlr/{project_id}/approve."""
    project_id: str
    document_type: str
    approved: bool
    approved_by: str
    approved_at: str
    content_sha256: str
    webhook_fired: bool
