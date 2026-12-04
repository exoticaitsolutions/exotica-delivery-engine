"""
Claude Haiku fallback classifier.
Used when infra-spec.json is not available -- classifies project type from
requirements.json and derives deployment decision.
"""

import json
import time
from loguru import logger
from app.core.config import settings


# Project type -> github workflow + terraform modules mapping
WORKFLOW_MAP = {
    "python-api":       ("python-api.yml",       ["ecr-repo", "ecs-service", "rds-postgres"]),
    "scraper-pipeline": ("scraper-task.yml",      ["ecr-repo", "ecs-scheduled-task", "rds-postgres"]),
    "fullstack":        ("fullstack.yml",         ["ecr-repo", "ecs-service", "rds-postgres", "s3-cloudfront"]),
    "frontend":         ("frontend-static.yml",   ["s3-cloudfront"]),
    "ai-agent":         ("python-api.yml",        ["ecr-repo", "ecs-service", "rds-postgres"]),
    "voice-bot":        ("python-api.yml",        ["ecr-repo", "ecs-service"]),
    "data-pipeline":    ("scraper-task.yml",      ["ecr-repo", "ecs-scheduled-task", "rds-postgres"]),
    "dashboard":        ("frontend-static.yml",   ["s3-cloudfront"]),
    "automation":       ("python-api.yml",        ["ecr-repo", "lambda-function"]),
}

COMPUTE_MAP = {
    "python-api":       "fargate-service",
    "scraper-pipeline": "fargate-scheduled-task",
    "fullstack":        "fargate-service",
    "frontend":         "s3-cloudfront",
    "ai-agent":         "fargate-service",
    "voice-bot":        "fargate-service",
    "data-pipeline":    "fargate-scheduled-task",
    "dashboard":        "s3-cloudfront",
    "automation":       "lambda",
}


def classify_from_requirements(prd: dict, project_id: str) -> dict:
    """
    Derive a deployment decision from requirements.json without calling Claude.
    Uses project_type and non_functional_requirements from the PRD.

    Args:
        prd: Requirements JSON dict.
        project_id: For logging.

    Returns:
        Decision dict matching DeploymentDecision schema.
    """
    project_type = prd.get("project_type", "python-api")
    nfr = prd.get("non_functional_requirements", {})
    compute_rec = prd.get("compute_recommendation", {})

    workflow, modules = WORKFLOW_MAP.get(project_type, WORKFLOW_MAP["python-api"])
    compute_type = compute_rec.get("recommended") or COMPUTE_MAP.get(project_type, "fargate-service")

    requires_db = project_type not in ("frontend", "dashboard")
    geography = nfr.get("geography", "Canada only")
    region = "ca-central-1" if "canada" in geography.lower() else "us-east-1"

    cost = compute_rec.get("estimated_monthly_cost_usd", {})
    cost_low = cost.get("low", 40)
    cost_high = cost.get("high", 80)

    logger.info(
        "[{}] Classified from PRD: type={}, compute={}, workflow={}",
        project_id, project_type, compute_type, workflow,
    )

    return {
        "source": "repo-scan",
        "compute_type": compute_type,
        "github_workflow": workflow,
        "terraform_modules": modules,
        "requires_db": requires_db,
        "aws_region": region,
        "account_type": "client",
        "cost_estimate": {"low": cost_low, "high": cost_high},
        "tags": {
            "project": prd.get("project_name", "unknown"),
            "client": prd.get("client_name", "unknown"),
            "environment": "production",
            "managed-by": "terraform",
        },
    }
