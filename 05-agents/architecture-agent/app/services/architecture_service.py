"""
Architecture service -- orchestrates PRD reading, Claude Sonnet call, and storage.
"""

import json
import time
import datetime
from loguru import logger

from app.core.config import settings
from app.core.storage import read_file, write_file
from app.schemas.architecture import (
    GenerateArchitectureResponse,
    ArchitectureResponse,
    ApproveResponse,
)
from app.services.prompt_loader import load_prompt
from app.services.response_parser import parse_architecture_response, ParseError
from app.services.blueprint_service import generate_blueprint


def _template_type(prd: dict) -> str:
    """Derive template name from project_type in PRD."""
    mapping = {
        "python-api": "python-fastapi",
        "scraper-pipeline": "scraper-pipeline",
        "fullstack": "fullstack",
        "frontend": "nextjs-frontend",
        "ai-agent": "python-fastapi",
        "voice-bot": "python-fastapi",
        "data-pipeline": "scraper-pipeline",
        "dashboard": "nextjs-frontend",
        "automation": "python-fastapi",
    }
    return mapping.get(prd.get("project_type", ""), "python-fastapi")


async def generate_and_save(project_id: str) -> GenerateArchitectureResponse:
    """
    Load approved PRD, call Claude Sonnet, parse and save architecture artifacts.

    Args:
        project_id: ADE project identifier. requirements-approved.json must exist.

    Returns:
        GenerateArchitectureResponse with storage URIs and cost data.

    Raises:
        FileNotFoundError: If requirements-approved.json not found.
        ParseError: If Claude response cannot be parsed.
    """
    # 1. Load approved PRD
    approved_bytes = read_file(f"{project_id}/requirements-approved.json")
    approved_data = json.loads(approved_bytes)
    prd = approved_data.get("requirements_snapshot", approved_data)

    template_type = _template_type(prd)
    logger.info("[{}] Generating architecture. template={}", project_id, template_type)

    # 2. Build prompt
    prompt_template = load_prompt()
    user_prompt = (
        prompt_template
        .replace("{{PRD_JSON}}", json.dumps(prd, indent=2))
        .replace("{{PROJECT_ID}}", project_id)
        .replace("{{TEMPLATE_TYPE}}", template_type)
        .replace("{{ISO_TIMESTAMP}}", datetime.datetime.utcnow().isoformat() + "Z")
    )

    # 3. Call Claude Sonnet
    import anthropic
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    system_msg = (
        "You are the lead architect at Exotica IT Solutions. "
        "Output ONLY the two artifacts below — no introduction, no explanation, no code fences around the markers. "
        "Use EXACTLY the marker lines as specified: ---CLAUDE.MD START--- / ---CLAUDE.MD END--- "
        "and ---INFRA-SPEC START--- / ---INFRA-SPEC END---. "
        "Do not add backticks or any other characters to the marker lines themselves."
    )

    start_ms = time.time() * 1000
    response = client.messages.create(
        model=settings.CLAUDE_ARCHITECTURE_MODEL,
        max_tokens=settings.CLAUDE_MAX_TOKENS,
        system=system_msg,
        messages=[{"role": "user", "content": user_prompt}],
    )
    latency_ms = round(time.time() * 1000 - start_ms, 1)
    raw_text = response.content[0].text
    stop_reason = response.stop_reason

    input_tokens = response.usage.input_tokens
    output_tokens = response.usage.output_tokens
    # Sonnet pricing: $3/1M input, $15/1M output
    cost_usd = round((input_tokens * 0.000003) + (output_tokens * 0.000015), 6)

    logger.info(
        "[{}] Claude Sonnet done: {}+{} tokens, ${:.4f}, {}ms, stop_reason={}",
        project_id, input_tokens, output_tokens, cost_usd, latency_ms, stop_reason,
    )
    if stop_reason == "max_tokens":
        logger.error(
            "[{}] Response TRUNCATED at {} tokens — increase CLAUDE_MAX_TOKENS (currently {})",
            project_id, output_tokens, settings.CLAUDE_MAX_TOKENS,
        )

    # 4. Parse response
    claude_md, infra_spec = parse_architecture_response(raw_text, project_id)

    # 5. Generate human-readable blueprint
    blueprint_md = generate_blueprint(project_id, infra_spec)

    # 6. Save artifacts
    claude_md_uri = write_file(f"{project_id}/architecture/CLAUDE.md", claude_md)
    infra_spec_uri = write_file(
        f"{project_id}/architecture/infra-spec.json",
        json.dumps(infra_spec, indent=2),
    )
    blueprint_uri = write_file(f"{project_id}/architecture/blueprint.md", blueprint_md)

    # 7. Log LLM call
    llm_log = {
        "service": "architecture-agent",
        "operation": "architecture_generation",
        "project_id": project_id,
        "model": settings.CLAUDE_ARCHITECTURE_MODEL,
        "tokens_in": input_tokens,
        "tokens_out": output_tokens,
        "cost_usd": cost_usd,
        "latency_ms": latency_ms,
    }
    log_entry = json.dumps(llm_log) + "\n"
    try:
        existing = read_file(f"{project_id}/llm-calls.jsonl").decode("utf-8")
        write_file(f"{project_id}/llm-calls.jsonl", existing + log_entry)
    except FileNotFoundError:
        write_file(f"{project_id}/llm-calls.jsonl", log_entry)

    logger.info("[{}] Architecture saved. compute={}", project_id, infra_spec.get("compute", {}).get("model"))

    return GenerateArchitectureResponse(
        project_id=project_id,
        infra_spec=infra_spec,
        claude_md_storage_uri=claude_md_uri,
        infra_spec_storage_uri=infra_spec_uri,
        blueprint_storage_uri=blueprint_uri,
        llm_cost_usd=cost_usd,
        tokens_used=input_tokens + output_tokens,
    )


async def get_architecture(project_id: str) -> ArchitectureResponse:
    """Load and return stored architecture artifacts for a project."""
    infra_bytes = read_file(f"{project_id}/architecture/infra-spec.json")
    infra_spec = json.loads(infra_bytes)

    # Resolve claude_md URI
    if settings.LOCAL_STORAGE_PATH:
        claude_md_uri = f"{settings.LOCAL_STORAGE_PATH}/{project_id}/architecture/CLAUDE.md"
    else:
        claude_md_uri = f"s3://{settings.S3_BUCKET}/{project_id}/architecture/CLAUDE.md"

    # Check approval status
    approved = False
    approved_by = None
    approved_at = None
    try:
        approved_bytes = read_file(f"{project_id}/architecture/architecture-approved.json")
        approved_data = json.loads(approved_bytes)
        approved = True
        approved_by = approved_data.get("approved_by")
        approved_at = approved_data.get("approved_at")
    except FileNotFoundError:
        pass

    return ArchitectureResponse(
        project_id=project_id,
        infra_spec=infra_spec,
        claude_md_storage_uri=claude_md_uri,
        approved=approved,
        approved_by=approved_by,
        approved_at=approved_at,
    )


async def approve_architecture(
    project_id: str,
    approved_by: str,
    background_tasks,
) -> ApproveResponse:
    """
    Gate 2: Mark architecture as approved.
    Saves architecture-approved.json and optionally fires N8N webhook.
    """
    # Verify infra-spec exists
    infra_bytes = read_file(f"{project_id}/architecture/infra-spec.json")
    infra_spec = json.loads(infra_bytes)

    approved_at = datetime.datetime.utcnow().isoformat() + "Z"

    approval_record = {
        "project_id": project_id,
        "approved_by": approved_by,
        "approved_at": approved_at,
        "infra_spec_snapshot": infra_spec,
    }
    write_file(
        f"{project_id}/architecture/architecture-approved.json",
        json.dumps(approval_record, indent=2),
    )
    logger.info("[{}] Gate 2 APPROVED by {} at {}", project_id, approved_by, approved_at)

    webhook_fired = False
    if settings.GATE2_WEBHOOK_URL:
        background_tasks.add_task(_fire_webhook, project_id, approved_by)
        webhook_fired = True

    return ApproveResponse(
        project_id=project_id,
        approved=True,
        approved_by=approved_by,
        approved_at=approved_at,
        webhook_fired=webhook_fired,
    )


async def _fire_webhook(project_id: str, approved_by: str):
    """Fire Gate 2 N8N webhook in background."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                settings.GATE2_WEBHOOK_URL,
                json={"project_id": project_id, "gate": "2", "approved_by": approved_by},
            )
        logger.info("[{}] Gate 2 webhook fired: {}", project_id, settings.GATE2_WEBHOOK_URL)
    except Exception as e:
        logger.error("[{}] Gate 2 webhook failed: {}", project_id, e)
