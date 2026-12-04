"""Pydantic schemas for the Documents Agent."""

from pydantic import BaseModel
from typing import Optional


class GenerateDocumentResponse(BaseModel):
    """Response from POST /generate-sow/{project_id} or /generate-hlr/{project_id}."""
    project_id: str
    document_type: str          # "sow" | "hlr"
    storage_uri: str            # path/URI to the .docx file
    content_uri: str            # path/URI to the -content.json (Claude's raw output)
    llm_cost_usd: float
    tokens_used: int


class DocumentStatusResponse(BaseModel):
    """Response from GET /sow/{project_id} or /hlr/{project_id}."""
    project_id: str
    document_type: str
    storage_uri: str
    approved: bool
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None


class ApproveRequest(BaseModel):
    """Request body for approval endpoints."""
    approved_by: str = "Rohitash"
    notes: Optional[str] = None


class ApproveResponse(BaseModel):
    """Response from POST /sow/{project_id}/approve or /hlr/{project_id}/approve."""
    project_id: str
    document_type: str
    approved: bool
    approved_by: str
    approved_at: str
    webhook_fired: bool
