"""Pydantic schemas for requirements agent."""

from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Any, Optional


class ExtractResponse(BaseModel):
    """Response from POST /extract-requirements/{project_id}."""
    project_id: str
    requirements: dict[str, Any]
    llm_cost_usd: float | None  # None when the model has no known price
    tokens_used: int
    storage_uri: str


class RequirementsResponse(BaseModel):
    """Response from GET /requirements/{project_id}."""
    project_id: str
    requirements: dict[str, Any]
    content_sha256: str = Field(description="Send this back when approving.")
    approved: bool = Field(description="True only if the approval matches the current PRD.")
    approval_stale: bool = False
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    unresolved_open_questions: list[str] = []


class ApproveRequest(BaseModel):
    """Body for POST /requirements/{project_id}/approve. The approver comes from the token."""
    model_config = ConfigDict(extra="forbid")
    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$", description="From GET /requirements/{project_id}.")
    notes: Optional[str] = Field(default=None, max_length=2000)


class ApproveResponse(BaseModel):
    """Response from POST /requirements/{project_id}/approve."""
    project_id: str
    approved: bool
    approved_by: str
    approved_at: str
    content_sha256: str
    webhook_fired: bool


class ResolveQuestionRequest(BaseModel):
    """Answer an open question, or explicitly accept its stated assumption."""
    model_config = ConfigDict(extra="forbid")
    answer: Optional[str] = Field(default=None, min_length=1, max_length=4000)
    accept_assumption: bool = False

    @model_validator(mode="after")
    def _exactly_one(self) -> "ResolveQuestionRequest":
        if bool(self.answer) == self.accept_assumption:
            raise ValueError("Give either an answer or accept_assumption=true, not both or neither.")
        return self


class EditRequest(BaseModel):
    """Request body for POST /requirements/{project_id}/edit."""
    requirements: dict[str, Any]
