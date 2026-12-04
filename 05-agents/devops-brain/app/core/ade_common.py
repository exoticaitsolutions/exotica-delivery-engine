"""
Shared helpers for ADE services: API-token auth, content hashes for gate
approvals, and LLM cost and output checks.

Canonical copy: 05-agents/shared/ade_common.py. Each service has an identical
copy at app/core/ade_common.py, because services build from their own folder.
Edit this file, then run `python 05-agents/shared/sync.py`; CI fails when a
copy differs.

Each service's Settings must define ADE_API_TOKENS (str) and
ADE_ALLOW_MOCK_LLM (bool).
"""

import hashlib
import hmac
import json
import re
from collections.abc import Callable
from typing import Any

from fastapi import Header, HTTPException, Request, status
from fastapi.responses import JSONResponse
from loguru import logger

from app.core.config import settings

# ── Content hashes (gate approvals) ──────────────────────────────────────────


def canonical_json(data: Any) -> bytes:
    """Stable bytes for a JSON value, so formatting never changes its hash."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_sha256(data: Any) -> str:
    return sha256_hex(canonical_json(data))


def require_matching_hash(reviewed_sha256: str, current_sha256: str, what: str) -> None:
    """Refuse an approval unless the reviewer saw exactly the current content."""
    if not hmac.compare_digest(reviewed_sha256.encode(), current_sha256.encode()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "CONTENT_CHANGED",
                "message": f"The {what} changed since it was reviewed. "
                "Reload it, review again and approve the current version.",
                "current_sha256": current_sha256,
            },
        )


def gate_conflict(code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"code": code, "message": message})


def load_approved_prd(read_file: Callable[[str], bytes], project_id: str) -> tuple[dict, str]:
    """
    The PRD exactly as approved at Gate 1, and its hash. Refuses an approval
    that doesn't match its snapshot, and a PRD edited after approval.
    """
    record = json.loads(read_file(f"{project_id}/requirements-approved.json"))
    prd = record.get("requirements_snapshot")
    approved_sha256 = record.get("content_sha256")
    if prd is None or approved_sha256 != json_sha256(prd):
        raise gate_conflict(
            "GATE1_INVALID",
            "The Gate 1 approval has no content hash or doesn't match its snapshot. "
            "Approve the PRD again.",
        )
    current = json.loads(read_file(f"{project_id}/requirements.json"))
    if json_sha256(current) != approved_sha256:
        raise gate_conflict(
            "GATE1_STALE", "The PRD was edited after Gate 1 approval. Approve the current PRD first."
        )
    return prd, approved_sha256


# ── API tokens ───────────────────────────────────────────────────────────────
# ADE_API_TOKENS="alice:<sha256 of token>,bob:<sha256 of token>"
# Only hashes are configured; each person keeps their own token. Create one:
#   python -c "import secrets,hashlib;t=secrets.token_urlsafe(32);print(t);print(hashlib.sha256(t.encode()).hexdigest())"

_NAME = re.compile(r"^[A-Za-z0-9._@-]{1,64}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def parse_token_spec(spec: str) -> dict[str, str]:
    """Return {sha256: name}. Raises ValueError on a malformed entry."""
    tokens: dict[str, str] = {}
    for entry in spec.split(","):
        entry = entry.strip()
        if not entry:
            continue
        name, _, digest = entry.partition(":")
        if not _NAME.match(name) or not _SHA256.match(digest):
            raise ValueError("ADE_API_TOKENS entries must look like name:<64 lowercase hex>")
        tokens[digest] = name
    return tokens


def identify(token: str, spec: str) -> str | None:
    """Name of the person whose token this is, or None."""
    digest = sha256_hex(token.encode("utf-8")).encode()
    match = None
    for known, name in parse_token_spec(spec).items():
        if hmac.compare_digest(known.encode(), digest):
            match = name
    return match


def _unauthorized(message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "UNAUTHENTICATED", "message": message},
        headers={"WWW-Authenticate": "Bearer"},
    )


async def require_user(authorization: str | None = Header(default=None)) -> str:
    """FastAPI dependency: the caller's name from their bearer token. Fails closed."""
    spec = settings.ADE_API_TOKENS
    if not spec.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "AUTH_NOT_CONFIGURED",
                "message": "ADE_API_TOKENS is not set; this service refuses requests until it is.",
            },
        )
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise _unauthorized("Send 'Authorization: Bearer <your ADE token>'.")
    user = identify(token.strip(), spec)
    if user is None:
        logger.warning("Rejected a request with an unknown API token")
        raise _unauthorized("Unknown token.")
    return user


# ── LLM calls ────────────────────────────────────────────────────────────────

# USD per million tokens (input, output). Checked 2026-12-04 against the Claude
# API reference. Dated IDs such as claude-haiku-4-5-20251001 match by prefix.
PRICES_PER_MTOK: dict[str, tuple[float, float]] = {
    "claude-haiku-4-5": (1.00, 5.00),
    "claude-sonnet-4-6": (3.00, 15.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}
# Claude Haiku 5.5 charges more when the prompt is over 100K tokens.
HAIKU_5_5_LONG_PROMPT_TOKENS = 100_000
HAIKU_5_5_LONG_PRICES = (0.50, 2.50)


def llm_cost_usd(model: str, tokens_in: int, tokens_out: int) -> float | None:
    """Cost of one call, or None (with a warning) for a model without a price."""
    key = next((k for k in PRICES_PER_MTOK if model == k or model.startswith(k + "-")), None)
    if key is None:
        logger.warning("No price for model {}; cost not recorded", model)
        return None
    price_in, price_out = PRICES_PER_MTOK[key]
    if key == "claude-haiku-5-5" and tokens_in > HAIKU_5_5_LONG_PROMPT_TOKENS:
        price_in, price_out = HAIKU_5_5_LONG_PRICES
    return round((tokens_in * price_in + tokens_out * price_out) / 1_000_000, 6)


class LLMOutputError(RuntimeError):
    """The model's output can't be used (truncated, refused, or no key)."""


def check_complete(response: Any, operation: str) -> None:
    """Refuse truncated or refused output instead of saving half a document."""
    reason = getattr(response, "stop_reason", None)
    if reason == "max_tokens":
        raise LLMOutputError(
            f"{operation}: the model hit max_tokens, so the output is truncated and was not "
            "saved. Raise CLAUDE_MAX_TOKENS or shorten the input."
        )
    if reason == "refusal":
        raise LLMOutputError(f"{operation}: the model declined to answer; nothing was saved.")


def ensure_mock_allowed(operation: str) -> None:
    """Called when ANTHROPIC_API_KEY is empty: mock output only where explicitly allowed."""
    if not settings.ADE_ALLOW_MOCK_LLM:
        raise LLMOutputError(
            f"{operation}: ANTHROPIC_API_KEY is not set. Set it, or set "
            "ADE_ALLOW_MOCK_LLM=true for tests and local demos only."
        )
    logger.warning("{}: returning MOCK output (ADE_ALLOW_MOCK_LLM=true)", operation)


async def llm_error_handler(request: Request, exc: LLMOutputError) -> JSONResponse:
    logger.error("{} {} failed: {}", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={"error": {"code": "LLM_OUTPUT_UNUSABLE", "message": str(exc)}},
    )
