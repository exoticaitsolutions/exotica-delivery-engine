"""
Parses Claude Sonnet response into CLAUDE.md text and infra-spec JSON.
Looks for ---CLAUDE.MD START--- / ---CLAUDE.MD END--- and
---INFRA-SPEC START--- / ---INFRA-SPEC END--- markers.
"""

import json
import re
from loguru import logger


class ParseError(Exception):
    """Raised when expected markers are missing or JSON is invalid."""


def parse_architecture_response(raw: str, project_id: str) -> tuple[str, dict]:
    """
    Parse raw Claude response into (claude_md_text, infra_spec_dict).

    Handles common Claude formatting quirks:
    - Code fences wrapping the markers (```---CLAUDE.MD START---)
    - Extra spaces inside marker dashes (--- CLAUDE.MD START ---)
    - Case variations

    Args:
        raw: Full text response from Claude Sonnet.
        project_id: Used for log correlation.

    Returns:
        Tuple of (claude_md_text, infra_spec_dict)

    Raises:
        ParseError: If markers are missing or infra-spec JSON is invalid.
    """
    # Strip markdown code fences that Claude sometimes wraps around marker lines
    # e.g.  ```---CLAUDE.MD START---  →  ---CLAUDE.MD START---
    cleaned = re.sub(r"`{1,3}\s*\n?\s*(---)", r"\1", raw)
    cleaned = re.sub(r"(---)\s*\n?\s*`{1,3}", r"\1", cleaned)

    # Extract CLAUDE.md — tolerates extra spaces inside dashes
    claude_md_match = re.search(
        r"-{3,}\s*CLAUDE\.MD START\s*-{3,}(.*?)-{3,}\s*CLAUDE\.MD END\s*-{3,}",
        cleaned,
        re.DOTALL | re.IGNORECASE,
    )
    if not claude_md_match:
        logger.error(
            "[{}] CLAUDE.MD markers not found. Raw response (first 1500 chars):\n{}",
            project_id,
            raw[:1500],
        )
        raise ParseError("CLAUDE.MD START/END markers not found in response")

    claude_md = claude_md_match.group(1).strip()

    # Extract infra-spec JSON
    infra_match = re.search(
        r"-{3,}\s*INFRA-SPEC START\s*-{3,}(.*?)-{3,}\s*INFRA-SPEC END\s*-{3,}",
        cleaned,
        re.DOTALL | re.IGNORECASE,
    )
    if not infra_match:
        logger.error(
            "[{}] INFRA-SPEC markers not found. Raw response (first 1500 chars):\n{}",
            project_id,
            raw[:1500],
        )
        raise ParseError("INFRA-SPEC START/END markers not found in response")

    infra_raw = infra_match.group(1).strip()

    # Strip JSON code fences if present (```json ... ```)
    infra_raw = re.sub(r"^```(?:json)?\s*\n?", "", infra_raw)
    infra_raw = re.sub(r"\n?```\s*$", "", infra_raw)

    # Validate JSON
    try:
        infra_spec = json.loads(infra_raw)
    except json.JSONDecodeError as e:
        logger.error("[{}] infra-spec JSON is invalid: {}", project_id, e)
        logger.error("[{}] Raw infra-spec text:\n{}", project_id, infra_raw[:500])
        raise ParseError(f"infra-spec is not valid JSON: {e}") from e

    # Basic validation
    required_keys = {"project_id", "compute", "github_workflow", "terraform_modules"}
    missing = required_keys - set(infra_spec.keys())
    if missing:
        logger.warning("[{}] infra-spec missing keys: {}", project_id, missing)

    logger.info(
        "[{}] Parsed response: CLAUDE.md {} chars, infra-spec compute={}",
        project_id,
        len(claude_md),
        infra_spec.get("compute", {}).get("model", "unknown"),
    )

    return claude_md, infra_spec
