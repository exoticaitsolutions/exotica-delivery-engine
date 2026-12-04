"""Tests for response_parser."""

import pytest
from app.services.response_parser import parse_architecture_response, ParseError

VALID_RESPONSE = """
---CLAUDE.MD START---
# PROJECT OVERVIEW
Test project
---CLAUDE.MD END---

---INFRA-SPEC START---
{
  "project_id": "2026-03-03-test",
  "compute": {"model": "fargate-service", "cpu": 256, "memory_mb": 512},
  "github_workflow": "python-api.yml",
  "terraform_modules": ["ecr-repo", "ecs-service"]
}
---INFRA-SPEC END---
"""


def test_parse_valid_response():
    claude_md, infra_spec = parse_architecture_response(VALID_RESPONSE, "test-id")
    assert "PROJECT OVERVIEW" in claude_md
    assert infra_spec["compute"]["model"] == "fargate-service"
    assert infra_spec["github_workflow"] == "python-api.yml"


def test_parse_missing_claude_md_markers():
    with pytest.raises(ParseError, match="CLAUDE.MD"):
        parse_architecture_response("no markers here", "test-id")


def test_parse_missing_infra_spec_markers():
    partial = "---CLAUDE.MD START---\ncontent\n---CLAUDE.MD END---"
    with pytest.raises(ParseError, match="INFRA-SPEC"):
        parse_architecture_response(partial, "test-id")


def test_parse_invalid_json():
    bad = "---CLAUDE.MD START---\ncontent\n---CLAUDE.MD END---\n---INFRA-SPEC START---\nnot json\n---INFRA-SPEC END---"
    with pytest.raises(ParseError, match="valid JSON"):
        parse_architecture_response(bad, "test-id")
