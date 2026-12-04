"""Shared helpers (05-agents/shared/ade_common.py; identical copy in every service)."""

import hashlib
from types import SimpleNamespace

import pytest

from app.core.ade_common import (
    LLMOutputError,
    check_complete,
    identify,
    json_sha256,
    llm_cost_usd,
    parse_token_spec,
)

ALICE = hashlib.sha256(b"alice-token").hexdigest()
BOB = hashlib.sha256(b"bob-token").hexdigest()


def test_json_hash_ignores_key_order_and_formatting():
    assert json_sha256({"a": 1, "b": [1, 2]}) == json_sha256({"b": [1, 2], "a": 1})
    assert json_sha256({"a": 1}) != json_sha256({"a": 2})


def test_identifies_each_token_owner():
    spec = f"alice:{ALICE}, bob:{BOB}"
    assert identify("alice-token", spec) == "alice"
    assert identify("bob-token", spec) == "bob"
    assert identify("eve-token", spec) is None


@pytest.mark.parametrize(
    "spec", ["alice", "alice:short", f":{ALICE}", f"al ice:{ALICE}", f"alice:{ALICE.upper()}"]
)
def test_rejects_malformed_token_spec(spec):
    with pytest.raises(ValueError):
        parse_token_spec(spec)


@pytest.mark.parametrize(
    ("model", "tokens_in", "tokens_out", "expected"),
    [
        ("claude-haiku-4-5-20251001", 1_000_000, 1_000_000, 6.0),
        ("claude-sonnet-4-6", 1_000_000, 1_000_000, 18.0),
        ("claude-sonnet-5-5", 1_000_000, 1_000_000, 12.0),
        ("claude-haiku-5-5", 100_000, 0, 0.01),
        ("claude-haiku-5-5", 200_000, 0, 0.1),
    ],
)
def test_cost_uses_current_prices(model, tokens_in, tokens_out, expected):
    assert llm_cost_usd(model, tokens_in, tokens_out) == pytest.approx(expected)


def test_unknown_model_has_no_cost_rather_than_zero():
    assert llm_cost_usd("some-future-model", 10, 10) is None


@pytest.mark.parametrize("reason", ["max_tokens", "refusal"])
def test_refuses_truncated_or_refused_output(reason):
    with pytest.raises(LLMOutputError):
        check_complete(SimpleNamespace(stop_reason=reason), "test")


def test_accepts_complete_output():
    check_complete(SimpleNamespace(stop_reason="end_turn"), "test")
