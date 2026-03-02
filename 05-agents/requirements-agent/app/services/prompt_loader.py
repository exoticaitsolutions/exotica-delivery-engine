"""
Loads the requirements extraction prompt.
Priority: REQUIREMENTS_PROMPT_PATH env var → embedded inline prompt.
"""

import os
from pathlib import Path
from loguru import logger
from app.core.config import settings


# Embedded fallback prompt (shortened version — full prompt is in 01-prompts/ file)
EMBEDDED_PROMPT = """You are a senior software architect at Exotica IT Solutions. Read the meeting transcript and extract a structured PRD as JSON.

Output ONLY valid JSON. No prose. No markdown fences. No explanation outside the JSON.

Extract this exact structure:
{
  "project_id": "{{PROJECT_ID}}",
  "extracted_at": "{{TIMESTAMP}}",
  "input_type": "{{INPUT_TYPE}}",
  "project_name": "Short descriptive name (3-5 words)",
  "client_name": "Company or person from transcript, or Unknown",
  "summary": "3-sentence summary: what it does, who uses it, the business problem.",
  "project_type": "<python-api|scraper-pipeline|fullstack|frontend|ai-agent|voice-bot|data-pipeline|dashboard|automation>",
  "project_type_confidence": "<high|medium|low>",
  "project_type_reasoning": "One sentence.",
  "user_stories": [
    {"role": "who", "action": "what", "benefit": "why", "priority": "<must-have|should-have|nice-to-have>"}
  ],
  "functional_requirements": [
    {"id": "FR-001", "description": "Specific testable requirement", "priority": "<must-have|should-have|nice-to-have>", "source": "Quote from transcript"}
  ],
  "integrations": [
    {"name": "Third-party name", "direction": "<inbound|outbound|bidirectional>", "purpose": "What and why", "confirmed": true}
  ],
  "data_entities": [
    {"name": "EntityName", "description": "What this represents", "key_fields": ["field1"], "relationships": []}
  ],
  "non_functional_requirements": {
    "expected_users": "Estimate",
    "expected_requests_per_day": "<100|100-10K|>10K",
    "data_sensitivity": "<public|internal|confidential|regulated>",
    "uptime_requirement": "<best-effort|99%|99.9%>",
    "latency_requirement": "e.g. <2s page load",
    "geography": "Target regions"
  },
  "compute_recommendation": {
    "recommended": "<fargate-service|fargate-scheduled-task|lambda|s3-cloudfront|app-runner>",
    "reasoning": "One sentence.",
    "estimated_monthly_cost_usd": {"low": 0, "high": 0, "currency": "USD"}
  },
  "tech_stack_hints": {
    "language": "python|typescript|both|other",
    "framework": "fastapi|django|nextjs|react|none|other",
    "database": "postgresql|mysql|mongodb|sqlite|none|unknown",
    "queue": "sqs|redis|none|unknown",
    "special_libs": []
  },
  "open_questions": [
    {"id": "OQ-001", "question": "What is unclear?", "impact": "What decision blocked?", "assumption_if_not_answered": "What we assume"}
  ],
  "risk_flags": [
    {"flag": "Risk description", "severity": "<low|medium|high>", "mitigation": "Approach"}
  ],
  "out_of_scope": ["Thing NOT being built"],
  "estimated_complexity": "<small|medium|large|xlarge>",
  "complexity_reasoning": "One sentence."
}"""


def load_prompt() -> str:
    """
    Load requirements extraction prompt.
    Returns the full prompt string.
    """
    # 1. Try configured path
    if settings.REQUIREMENTS_PROMPT_PATH:
        path = Path(settings.REQUIREMENTS_PROMPT_PATH)
        if path.exists():
            logger.info(f"Loaded requirements prompt from: {path}")
            return path.read_text(encoding="utf-8")
        else:
            logger.warning(f"REQUIREMENTS_PROMPT_PATH not found: {path}, using embedded prompt")

    # 2. Try default path relative to repo root
    default_path = Path(__file__).parent.parent.parent.parent.parent / "01-prompts" / "requirements-extraction-v1-2026-03-01.md"
    if default_path.exists():
        logger.info(f"Loaded requirements prompt from default path: {default_path}")
        return default_path.read_text(encoding="utf-8")

    # 3. Fall back to embedded prompt
    logger.info("Using embedded requirements extraction prompt")
    return EMBEDDED_PROMPT
