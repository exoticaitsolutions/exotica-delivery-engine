"""
Loads SOW and HLR generation prompts.
Priority: {DOC_TYPE}_PROMPT_PATH env var -> default 01-prompts/ path -> embedded fallback.
"""

from pathlib import Path
from loguru import logger
from app.core.config import settings


# ── Embedded fallback prompts ─────────────────────────────────────────────────

EMBEDDED_SOW_PROMPT = """\
You are a senior business analyst at Exotica IT Solutions. You receive an approved Product \
Requirements Document (PRD) and must produce a structured Statement of Work (SOW) for the client.

Output ONLY a JSON object with the following fields. No introduction, no explanation.

Fields:
- client_name: string — from PRD
- project_name: string — from PRD
- date: string — today's date (ISO format)
- executive_summary: string — 2-3 sentences describing what will be built and why
- scope_items: list of strings — numbered scope items (what IS included)
- deliverables: list of objects with {name, description, acceptance_criteria}
- timeline_weeks: integer — realistic project timeline in weeks
- timeline_phases: list of objects with {phase, duration_weeks, description}
- team: list of objects with {role, responsibilities}
- cost_estimate_low: integer — minimum cost in CAD
- cost_estimate_high: integer — maximum cost in CAD
- payment_milestones: list of objects with {milestone, percentage, trigger}
- assumptions: list of strings — what Exotica assumes is true
- exclusions: list of strings — what is explicitly NOT included
- change_request_policy: string — one sentence on how changes are handled

PROJECT_ID: {{PROJECT_ID}}

APPROVED PRD:
```json
{{PRD_JSON}}
```

Output ONLY the JSON object. Start with { and end with }. No other text.
"""

EMBEDDED_HLR_PROMPT = """\
You are the lead architect at Exotica IT Solutions. You receive an approved Product Requirements \
Document (PRD) and must produce a High Level Response (HLR) — a technical proposal document \
sent to the client explaining the solution approach.

Output ONLY a JSON object with the following fields. No introduction, no explanation.

Fields:
- client_name: string — from PRD
- project_name: string — from PRD
- date: string — today's date (ISO format)
- overview: string — 3-4 sentences: what the system does, why this approach, key benefits
- business_requirements: list of objects with {requirement, solution_approach}
- technical_architecture: string — paragraph describing the overall architecture
- tech_stack: list of objects with {component, technology, rationale}
- integration_points: list of objects with {system, integration_method, notes}
- security_considerations: list of strings — key security measures
- infrastructure_overview: string — paragraph describing hosting, scaling, availability
- scalability_notes: string — how the system scales with growth
- timeline_milestones: list of objects with {milestone, week, deliverable}
- risks: list of objects with {risk, likelihood, mitigation}
- why_exotica: string — 2-3 sentences on why Exotica is the right partner

PROJECT_ID: {{PROJECT_ID}}

APPROVED PRD:
```json
{{PRD_JSON}}
```

Output ONLY the JSON object. Start with { and end with }. No other text.
"""


# ── Loader functions ──────────────────────────────────────────────────────────

def load_sow_prompt() -> str:
    """Load SOW generation prompt."""
    if settings.SOW_PROMPT_PATH:
        path = Path(settings.SOW_PROMPT_PATH)
        if path.exists():
            logger.info(f"Loaded SOW prompt from: {path}")
            return path.read_text(encoding="utf-8")
        logger.warning(f"SOW_PROMPT_PATH not found: {path}, falling back")

    default_path = (
        Path(__file__).parent.parent.parent.parent.parent
        / "01-prompts"
        / "sow-generation-v1-2026-03-01.md"
    )
    if default_path.exists():
        logger.info(f"Loaded SOW prompt from default path: {default_path}")
        return default_path.read_text(encoding="utf-8")

    logger.info("Using embedded SOW generation prompt")
    return EMBEDDED_SOW_PROMPT


def load_hlr_prompt() -> str:
    """Load HLR generation prompt."""
    if settings.HLR_PROMPT_PATH:
        path = Path(settings.HLR_PROMPT_PATH)
        if path.exists():
            logger.info(f"Loaded HLR prompt from: {path}")
            return path.read_text(encoding="utf-8")
        logger.warning(f"HLR_PROMPT_PATH not found: {path}, falling back")

    default_path = (
        Path(__file__).parent.parent.parent.parent.parent
        / "01-prompts"
        / "hlr-generation-v1-2026-03-01.md"
    )
    if default_path.exists():
        logger.info(f"Loaded HLR prompt from default path: {default_path}")
        return default_path.read_text(encoding="utf-8")

    logger.info("Using embedded HLR generation prompt")
    return EMBEDDED_HLR_PROMPT
