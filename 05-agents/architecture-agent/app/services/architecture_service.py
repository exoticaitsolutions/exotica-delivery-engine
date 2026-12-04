"""
Architecture service -- orchestrates PRD reading, Claude Sonnet call, and storage.
"""

import json
import time
import datetime
from loguru import logger

from app.core.ade_common import (
    LLMOutputError,
    check_complete,
    json_sha256,
    llm_cost_usd,
    load_approved_prd,
    require_matching_hash,
    sha256_hex,
)
from app.core.config import settings
from app.core.storage import read_file, write_file
from app.schemas.architecture import (
    ApproveRequest,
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
    # 1. Load the PRD exactly as approved at Gate 1
    prd, _ = load_approved_prd(read_file, project_id)

    template_type = _template_type(prd)
    logger.info("[{}] Generating architecture. template={}", project_id, template_type)

    # 2. Build prompt
    prompt_template = load_prompt()
    user_prompt = (
        prompt_template
        .replace("{{PRD_JSON}}", json.dumps(prd, indent=2))
        .replace("{{PROJECT_ID}}", project_id)
        .replace("{{TEMPLATE_TYPE}}", template_type)
        .replace("{{ISO_TIMESTAMP}}", datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z")
    )

    # 3. Call Claude Sonnet (no mock: a fake architecture must never reach Gate 2)
    if not settings.ANTHROPIC_API_KEY:
        raise LLMOutputError("architecture generation: ANTHROPIC_API_KEY is not set")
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
    cost_usd = llm_cost_usd(settings.CLAUDE_ARCHITECTURE_MODEL, input_tokens, output_tokens)

    logger.info(
        "[{}] Claude Sonnet done: {}+{} tokens, ${}, {}ms, stop_reason={}",
        project_id, input_tokens, output_tokens, cost_usd, latency_ms, stop_reason,
    )
    check_complete(response, f"[{project_id}] architecture generation")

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


ARTIFACTS = ("CLAUDE.md", "infra-spec.json", "blueprint.md")
GATE2_KEY = "{}/architecture/architecture-approved.json"


def _artifact_hashes(project_id: str) -> dict[str, str]:
    return {
        name: sha256_hex(read_file(f"{project_id}/architecture/{name}")) for name in ARTIFACTS
    }


def _load_gate2(project_id: str) -> dict | None:
    try:
        return json.loads(read_file(GATE2_KEY.format(project_id)))
    except FileNotFoundError:
        return None


async def get_architecture(project_id: str) -> ArchitectureResponse:
    """Artifacts, their hash (send it back when approving) and whether the approval is current."""
    infra_spec = json.loads(read_file(f"{project_id}/architecture/infra-spec.json"))
    if settings.LOCAL_STORAGE_PATH:
        claude_md_uri = f"{settings.LOCAL_STORAGE_PATH}/{project_id}/architecture/CLAUDE.md"
    else:
        claude_md_uri = f"s3://{settings.S3_BUCKET}/{project_id}/architecture/CLAUDE.md"

    artifact_sha256 = _artifact_hashes(project_id)
    content_sha256 = json_sha256(artifact_sha256)
    approval = _load_gate2(project_id)
    is_current = bool(approval) and approval.get("content_sha256") == content_sha256
    return ArchitectureResponse(
        project_id=project_id,
        infra_spec=infra_spec,
        claude_md_storage_uri=claude_md_uri,
        content_sha256=content_sha256,
        artifact_sha256=artifact_sha256,
        approved=is_current,
        approval_stale=bool(approval) and not is_current,
        approved_by=approval.get("approved_by") if is_current else None,
        approved_at=approval.get("approved_at") if is_current else None,
    )


async def approve_architecture(
    project_id: str,
    approved_by: str,
    request: ApproveRequest,
    background_tasks,
) -> ApproveResponse:
    """
    Gate 2. Approves exactly the CLAUDE.md, infra-spec.json and blueprint.md the
    reviewer saw (by hash), built from the PRD that is still approved at Gate 1.
    The runner checks CLAUDE.md against artifact_sha256 before building.
    """
    artifact_sha256 = _artifact_hashes(project_id)
    content_sha256 = json_sha256(artifact_sha256)
    require_matching_hash(request.content_sha256, content_sha256, "architecture")
    _, requirements_sha256 = load_approved_prd(read_file, project_id)
    infra_spec = json.loads(read_file(f"{project_id}/architecture/infra-spec.json"))

    approved_at = datetime.datetime.now(datetime.UTC).isoformat().replace("+00:00", "Z")
    approval_record = {
        "gate": "2",
        "project_id": project_id,
        "approved_by": approved_by,
        "approved_at": approved_at,
        "content_sha256": content_sha256,
        "artifact_sha256": artifact_sha256,
        "requirements_sha256": requirements_sha256,
        "notes": request.notes,
        "infra_spec_snapshot": infra_spec,
    }
    write_file(GATE2_KEY.format(project_id), json.dumps(approval_record, indent=2))
    logger.info("[{}] Gate 2 APPROVED by {} (sha256 {})", project_id, approved_by, content_sha256)

    webhook_fired = False
    if settings.GATE2_WEBHOOK_URL:
        background_tasks.add_task(_fire_webhook, project_id, approved_by)
        webhook_fired = True

    return ApproveResponse(
        project_id=project_id,
        approved=True,
        approved_by=approved_by,
        approved_at=approved_at,
        content_sha256=content_sha256,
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
