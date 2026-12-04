"""
Claude Haiku service — generates structured JSON content for SOW and HLR documents.
"""

import json
import time
import datetime
from loguru import logger
from app.core.ade_common import check_complete, ensure_mock_allowed, llm_cost_usd
from app.core.config import settings
from app.services.prompt_loader import load_sow_prompt, load_hlr_prompt


def generate_document_content(
    prd: dict,
    project_id: str,
    doc_type: str,
) -> tuple[dict, dict]:
    """
    Call Claude Haiku to generate structured content for SOW or HLR.

    Args:
        prd: Approved PRD dict (from requirements-approved.json).
        project_id: ADE project identifier.
        doc_type: "sow" or "hlr".

    Returns:
        Tuple of (content_dict, llm_log_dict).
        llm_log_dict is empty if API key not set (mock mode).
    """
    if not settings.ANTHROPIC_API_KEY:
        ensure_mock_allowed(f"[{project_id}] {doc_type} generation")
        return _mock_content(project_id, doc_type), {}

    prompt_template = load_sow_prompt() if doc_type == "sow" else load_hlr_prompt()
    timestamp = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z"

    user_message = (
        prompt_template
        .replace("{{PROJECT_ID}}", project_id)
        .replace("{{PRD_JSON}}", json.dumps(prd, indent=2))
        .replace("{{ISO_TIMESTAMP}}", timestamp)
    )

    import anthropic
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    start_ms = time.time() * 1000
    logger.info("[{}] Calling Claude Haiku for {} generation", project_id, doc_type.upper())

    response = client.messages.create(
        model=settings.CLAUDE_DOCUMENTS_MODEL,
        max_tokens=settings.CLAUDE_MAX_TOKENS,
        messages=[{"role": "user", "content": user_message}],
    )

    latency_ms = round(time.time() * 1000 - start_ms, 1)
    check_complete(response, f"[{project_id}] {doc_type} generation")
    raw_output = response.content[0].text.strip()

    content_dict = _parse_json(raw_output, project_id, doc_type)

    input_tokens = response.usage.input_tokens
    output_tokens = response.usage.output_tokens
    cost_usd = llm_cost_usd(settings.CLAUDE_DOCUMENTS_MODEL, input_tokens, output_tokens)

    llm_log = {
        "service": "documents-agent",
        "operation": f"{doc_type}_generation",
        "project_id": project_id,
        "model": settings.CLAUDE_DOCUMENTS_MODEL,
        "tokens_in": input_tokens,
        "tokens_out": output_tokens,
        "cost_usd": cost_usd,
        "latency_ms": latency_ms,
    }

    logger.info(
        "[{}] Claude done: {}+{} tokens, ${}, {}ms",
        project_id, input_tokens, output_tokens, cost_usd, latency_ms,
    )

    return content_dict, llm_log


def _parse_json(raw: str, project_id: str, doc_type: str) -> dict:
    """Parse JSON from Claude output, tolerating common formatting issues."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # Try to extract JSON block
    start = raw.find("{")
    end = raw.rfind("}") + 1
    if start >= 0 and end > start:
        try:
            return json.loads(raw[start:end])
        except json.JSONDecodeError as e:
            logger.error("[{}] Failed to parse {} JSON: {}", project_id, doc_type, e)
            logger.error("[{}] Raw output (first 500 chars):\n{}", project_id, raw[:500])
            raise ValueError(f"Claude returned invalid JSON for {doc_type}: {e}")

    raise ValueError(f"No JSON object found in Claude output for {doc_type}")


def _mock_content(project_id: str, doc_type: str) -> dict:
    """Return mock content for testing without API key."""
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z"
    if doc_type == "sow":
        return {
            "client_name": "Mock Client",
            "project_name": "Mock Project",
            "date": now[:10],
            "executive_summary": "This SOW was generated in mock mode (no API key set). Replace with real content.",
            "scope_items": ["User authentication", "Core feature implementation", "Testing and QA"],
            "deliverables": [
                {"name": "MVP", "description": "Minimum viable product", "acceptance_criteria": "All endpoints pass tests"}
            ],
            "timeline_weeks": 8,
            "timeline_phases": [
                {"phase": "Discovery", "duration_weeks": 1, "description": "Requirements refinement"},
                {"phase": "Development", "duration_weeks": 6, "description": "Core build"},
                {"phase": "Testing & Launch", "duration_weeks": 1, "description": "QA and deployment"},
            ],
            "team": [
                {"role": "Full Stack Developer", "responsibilities": "Backend and frontend implementation"},
                {"role": "DevOps Engineer", "responsibilities": "Infrastructure and CI/CD"},
            ],
            "cost_estimate_low": 15000,
            "cost_estimate_high": 25000,
            "payment_milestones": [
                {"milestone": "Project kickoff", "percentage": 30, "trigger": "Contract signed"},
                {"milestone": "MVP delivery", "percentage": 50, "trigger": "Acceptance testing passed"},
                {"milestone": "Launch", "percentage": 20, "trigger": "Production deployment"},
            ],
            "assumptions": ["Client provides domain access", "All integrations have sandbox environments"],
            "exclusions": ["Mobile app development", "Content creation", "Third-party licensing fees"],
            "change_request_policy": "Changes outside scope require a signed change request and may affect timeline and cost.",
        }
    else:
        return {
            "client_name": "Mock Client",
            "project_name": "Mock Project",
            "date": now[:10],
            "overview": "This HLR was generated in mock mode (no API key set). Replace with real content.",
            "business_requirements": [
                {"requirement": "User authentication", "solution_approach": "JWT-based auth with refresh tokens"}
            ],
            "technical_architecture": "FastAPI backend with PostgreSQL database, Next.js frontend, deployed on AWS ECS Fargate.",
            "tech_stack": [
                {"component": "Backend API", "technology": "FastAPI + SQLAlchemy 2.0", "rationale": "Async, fast, Pydantic v2 native"},
                {"component": "Database", "technology": "PostgreSQL 16 on RDS t4g.micro", "rationale": "Reliable, cost-effective ARM instance"},
                {"component": "Frontend", "technology": "Next.js 14 + TypeScript", "rationale": "SSR, type safety, Tailwind CSS"},
            ],
            "integration_points": [],
            "security_considerations": ["HTTPS everywhere", "Secrets in AWS Secrets Manager", "Non-root Docker containers"],
            "infrastructure_overview": "ECS Fargate with auto-scaling, RDS PostgreSQL, CloudFront CDN.",
            "scalability_notes": "Horizontal scaling via ECS task count. RDS read replicas available if needed.",
            "timeline_milestones": [
                {"milestone": "Infrastructure ready", "week": 1, "deliverable": "AWS environment configured"},
                {"milestone": "MVP", "week": 6, "deliverable": "Core features live"},
            ],
            "risks": [
                {"risk": "Scope creep", "likelihood": "medium", "mitigation": "Formal change request process"}
            ],
            "why_exotica": "Exotica IT Solutions specializes in rapid delivery of production-grade systems using our Autonomous Delivery Engine.",
        }
