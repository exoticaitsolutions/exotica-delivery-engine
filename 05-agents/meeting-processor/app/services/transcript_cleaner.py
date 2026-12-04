"""
Transcript cleaning service using Claude Haiku.
Takes raw MOM/transcript text and returns structured clean markdown.
Logs all Claude API calls with token counts and cost.
"""

import time
import json
from loguru import logger
from app.core.ade_common import LLMOutputError, check_complete, ensure_mock_allowed, llm_cost_usd
from app.core.config import settings


MOM_CLEANING_PROMPT = """You are a document cleaner at Exotica IT Solutions. You receive raw MOM (Minutes of Meeting) or transcript text and must restructure it into a clean, consistent markdown format.

Extract and output EXACTLY these sections in markdown:

## Meeting Details
- Date: YYYY-MM-DD (normalise to this format, or "Not specified")
- Time: HH:MM timezone (or "Not specified")
- Attendees: comma-separated list of names/roles
- Meeting type: Discovery call | Status update | Requirements review | Other

## Context
2-3 sentence background on what this meeting was about and what problem it addresses.

## Discussion Points
- Bullet list of topics discussed (factual, no editorialising)

## Decisions Made
1. Numbered list of decisions reached (not action items)

## Action Items
| Item | Owner | Deadline |
|------|-------|----------|
| ... | ... | ... |

## Requirements Identified
- Bullet list of system, feature, or technical requirements mentioned
- Flag unclear requirements with [UNCLEAR]

## Open Questions
- Items needing clarification before proceeding
- If none: "None identified."

Rules:
- If a section has no content, write "None identified."
- Keep ALL factual content — do not summarise away details
- If speaker names appear, label their contributions (e.g. "Rohit: suggested X")
- Do not add information not in the original text
- Output ONLY the structured markdown. No preamble, no closing remarks.
"""


def clean_transcript(raw_text: str, project_id: str) -> tuple[str, dict]:
    """
    Clean and structure raw MOM text using Claude Haiku.

    Args:
        raw_text: Raw extracted text from uploaded file.
        project_id: Used for log correlation.

    Returns:
        Tuple of (clean_transcript_markdown, llm_call_log_dict)
    """
    if not settings.ANTHROPIC_API_KEY:
        ensure_mock_allowed("transcript cleaning")
        return raw_text, {}

    import anthropic

    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    start_ms = time.time() * 1000
    logger.info(f"[{project_id}] Calling Claude Haiku for transcript cleaning ({len(raw_text)} chars input)")

    try:
        response = client.messages.create(
            model=settings.CLAUDE_CLEANING_MODEL,
            max_tokens=settings.CLAUDE_MAX_TOKENS,
            messages=[
                {
                    "role": "user",
                    "content": f"{MOM_CLEANING_PROMPT}\n\n---\n\nRAW TEXT:\n{raw_text}"
                }
            ]
        )

        latency_ms = round(time.time() * 1000 - start_ms, 1)
        check_complete(response, f"[{project_id}] transcript cleaning")
        clean_text = response.content[0].text

        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens
        cost_usd = llm_cost_usd(settings.CLAUDE_CLEANING_MODEL, input_tokens, output_tokens)

        llm_log = {
            "service": "meeting-processor",
            "operation": "transcript_cleaning",
            "project_id": project_id,
            "model": settings.CLAUDE_CLEANING_MODEL,
            "tokens_in": input_tokens,
            "tokens_out": output_tokens,
            "cost_usd": cost_usd,
            "latency_ms": latency_ms,
        }

        logger.info(
            "[{}] Claude cleaning done: {}->{} tokens, ${}, {}ms",
            project_id, input_tokens, output_tokens, cost_usd, latency_ms,
        )

        return clean_text, llm_log

    except LLMOutputError:
        raise
    except Exception as e:
        # No silent fallback to uncleaned text: the caller retries or a person decides.
        logger.exception("[{}] Claude API error during transcript cleaning", project_id)
        raise LLMOutputError(f"transcript cleaning failed: {type(e).__name__}") from e
