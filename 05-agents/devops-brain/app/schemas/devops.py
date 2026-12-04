"""Pydantic schemas for DevOps Brain service."""

from pydantic import BaseModel
from typing import Any, Optional


class CostEstimate(BaseModel):
    low: int
    high: int


class DeploymentDecision(BaseModel):
    """Full deployment decision returned by the DevOps Brain."""
    project_id: str
    decided_at: str
    source: str  # "infra-spec" | "repo-scan"
    compute_type: str  # fargate-service | lambda | fargate-scheduled-task | s3-cloudfront
    github_workflow: str  # python-api.yml | scraper-task.yml | frontend-static.yml | ...
    terraform_modules: list[str]
    requires_db: bool
    aws_region: str
    account_type: str  # client | exotica-internal
    cost_estimate: CostEstimate
    tags: dict[str, str]
    storage_uri: str
