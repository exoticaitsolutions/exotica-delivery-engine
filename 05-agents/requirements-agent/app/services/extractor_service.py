"""
PRD extraction via Claude Haiku.
Reads transcript, calls Claude, returns structured PRD JSON.
Logs all API calls with token counts and cost.
"""

import json
import time
import datetime
from loguru import logger
from app.core.ade_common import check_complete, ensure_mock_allowed, llm_cost_usd
from app.core.config import settings
from app.services.prompt_loader import load_prompt


def extract_requirements_from_transcript(
    transcript: str,
    project_id: str,
    input_type: str = "mom_upload",
) -> tuple[dict, dict]:
    """
    Call Claude Haiku to extract a structured PRD from the transcript.

    Args:
        transcript: Clean transcript markdown text.
        project_id: For log correlation.
        input_type: "mom_upload" | "audio_upload" | "live_recording"

    Returns:
        Tuple of (prd_dict, llm_log_dict)
    """
    if not settings.ANTHROPIC_API_KEY:
        ensure_mock_allowed("requirements extraction")
        return _mock_prd(project_id, input_type), {}

    import anthropic

    prompt_template = load_prompt()
    timestamp = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z"

    # Replace template placeholders in the prompt
    prompt = prompt_template.replace("{{PROJECT_ID}}", project_id)
    prompt = prompt.replace("{{ISO_TIMESTAMP}}", timestamp)
    prompt = prompt.replace("{{INPUT_TYPE}}", input_type)

    # Build the user message
    user_message = f"""{prompt}

---

TRANSCRIPT TO ANALYSE:

{transcript}

---

Output ONLY the JSON object. Start with {{ and end with }}. No other text."""

    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    start_ms = time.time() * 1000

    logger.info(f"[{project_id}] Calling Claude Haiku for requirements extraction ({len(transcript)} chars transcript)")

    try:
        response = client.messages.create(
            model=settings.CLAUDE_EXTRACTION_MODEL,
            max_tokens=settings.CLAUDE_MAX_TOKENS,
            messages=[{"role": "user", "content": user_message}]
        )

        latency_ms = round(time.time() * 1000 - start_ms, 1)
        check_complete(response, f"[{project_id}] requirements extraction")
        raw_output = response.content[0].text.strip()

        # Parse JSON — find the JSON object in the output
        prd_dict = _parse_json_output(raw_output, project_id)

        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        cost_usd = llm_cost_usd(settings.CLAUDE_EXTRACTION_MODEL, input_tokens, output_tokens)

        llm_log = {
            "service": "requirements-agent",
            "operation": "requirements_extraction",
            "project_id": project_id,
            "model": settings.CLAUDE_EXTRACTION_MODEL,
            "tokens_in": input_tokens,
            "tokens_out": output_tokens,
            "cost_usd": cost_usd,
            "latency_ms": latency_ms,
        }

        logger.info(
            "[{}] Extraction done: {}->{} tokens, ${}, {}ms",
            project_id, input_tokens, output_tokens, cost_usd, latency_ms,
        )

        return prd_dict, llm_log

    except Exception as e:
        logger.exception("[{}] Claude API error: {}", project_id, e)
        raise


def _parse_json_output(raw: str, project_id: str) -> dict:
    """Extract and parse JSON from Claude output."""
    # Try direct parse first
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
            logger.error(f"[{project_id}] Failed to parse Claude JSON output: {e}")
            logger.debug(f"Raw output: {raw[:500]}")
            raise ValueError(f"Claude returned invalid JSON: {e}")

    raise ValueError("No JSON object found in Claude output")


def _mock_prd(project_id: str, input_type: str) -> dict:
    """Return a mock PRD for testing without API key."""
    return {
        "project_id": project_id,
        "extracted_at": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z",
        "input_type": input_type,
        "project_name": "Mock Project (No API Key)",
        "client_name": "Unknown",
        "summary": "MOCK PRD — set ANTHROPIC_API_KEY to get real extraction. This is a placeholder showing the PRD structure.",
        "project_type": "python-api",
        "project_type_confidence": "low",
        "project_type_reasoning": "Mock value — API key not configured.",
        "user_stories": [
            {"role": "admin", "action": "upload MOM documents", "benefit": "get structured PRD", "priority": "must-have"}
        ],
        "functional_requirements": [
            {"id": "FR-001", "description": "System must accept MOM file uploads", "priority": "must-have", "source": "Mock"}
        ],
        "integrations": [],
        "data_entities": [],
        "non_functional_requirements": {
            "expected_users": "Unknown",
            "expected_requests_per_day": "<100",
            "data_sensitivity": "internal",
            "uptime_requirement": "99%",
            "latency_requirement": "<2s",
            "geography": "Canada"
        },
        "compute_recommendation": {
            "recommended": "fargate-service",
            "reasoning": "Mock value.",
            "estimated_monthly_cost_usd": {"low": 40, "high": 80, "currency": "USD"}
        },
        "tech_stack_hints": {
            "language": "python",
            "framework": "fastapi",
            "database": "postgresql",
            "queue": "none",
            "special_libs": []
        },
        "open_questions": [],
        "risk_flags": [],
        "out_of_scope": [],
        "estimated_complexity": "medium",
        "complexity_reasoning": "Mock value."
    }
