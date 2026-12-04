"""Tests for classifier_service."""

from app.services.classifier_service import classify_from_requirements


def test_classify_python_api():
    prd = {"project_type": "python-api", "project_name": "Test API", "client_name": "Acme",
           "non_functional_requirements": {"geography": "Canada only"},
           "compute_recommendation": {"recommended": "fargate-service",
                                      "estimated_monthly_cost_usd": {"low": 40, "high": 80}}}
    result = classify_from_requirements(prd, "test-id")
    assert result["compute_type"] == "fargate-service"
    assert result["github_workflow"] == "python-api.yml"
    assert "ecr-repo" in result["terraform_modules"]
    assert result["requires_db"] is True
    assert result["aws_region"] == "ca-central-1"


def test_classify_frontend():
    prd = {"project_type": "frontend", "project_name": "Landing Page", "client_name": "Acme",
           "non_functional_requirements": {"geography": "Canada only"},
           "compute_recommendation": {"recommended": "s3-cloudfront",
                                      "estimated_monthly_cost_usd": {"low": 5, "high": 15}}}
    result = classify_from_requirements(prd, "test-id")
    assert result["compute_type"] == "s3-cloudfront"
    assert result["github_workflow"] == "frontend-static.yml"
    assert result["requires_db"] is False


def test_classify_scraper():
    prd = {"project_type": "scraper-pipeline", "project_name": "Web Scraper", "client_name": "Acme",
           "non_functional_requirements": {"geography": "Canada only"},
           "compute_recommendation": {}}
    result = classify_from_requirements(prd, "test-id")
    assert result["compute_type"] == "fargate-scheduled-task"
    assert "ecs-scheduled-task" in result["terraform_modules"]
