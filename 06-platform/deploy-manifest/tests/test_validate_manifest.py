from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from validate_manifest import Manifest, main, warnings_for  # noqa: E402

EXAMPLES = sorted((HERE.parent / "examples").glob("*.yaml"))
BASE = yaml.safe_load((HERE.parent / "examples" / "backend-api.yaml").read_text(encoding="utf-8"))


def _with(**changes):
    data = copy.deepcopy(BASE)
    for dotted, value in changes.items():
        target = data
        *parents, leaf = dotted.split("__")
        for key in parents:
            target = target[key]
        target[leaf] = value
    return data


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_examples_are_valid(path):
    assert main(["validate_manifest.py", str(path)]) == 0


@pytest.mark.parametrize(
    "changes",
    [
        {"environments": ["dev"]},
        {"environments": ["dev", "prod", "qa"]},
        {"project": "Acme_Orders"},
        {"units__api__memory": 3000},
        {"units__api__cpu": 300},
        {"units__api__min_count": 3},
        {"units__api__pattern": "kubernetes"},
        {"units__api__surprise": True},
        {"resources__db__size": "m5.24xlarge"},
        {"units": {}},
    ],
    ids=str,
)
def test_invalid_manifests_are_rejected(changes):
    with pytest.raises(ValidationError):
        Manifest.model_validate(_with(**changes))


def test_lambda_api_timeout_capped_by_api_gateway():
    data = _with(units={"api": {"pattern": "lambda-api", "path": "backend", "timeout": 60}})
    with pytest.raises(ValidationError):
        Manifest.model_validate(data)


def test_scheduled_worker_needs_schedule():
    data = _with(units={"job": {"pattern": "lambda-worker", "path": "backend", "trigger": "schedule"}}, resources={})
    with pytest.raises(ValidationError):
        Manifest.model_validate(data)


def test_database_needs_compute_unit():
    data = _with(units={"web": {"pattern": "static-site", "path": "frontend", "build": "npm run build", "out": "out"}})
    with pytest.raises(ValidationError):
        Manifest.model_validate(data)


def test_migrate_command_needs_database():
    data = _with(resources={})
    with pytest.raises(ValidationError):
        Manifest.model_validate(data)


def test_warns_about_unbuilt_patterns_and_single_prod_task():
    data = yaml.safe_load((HERE.parent / "examples" / "fullstack.yaml").read_text(encoding="utf-8"))
    data["units"]["api"]["max_count"] = 1
    found = warnings_for(Manifest.model_validate(data))
    assert any("'web' uses 'static-site'" in w for w in found)
    assert any("single task in prod" in w for w in found)


def test_backend_example_has_no_warnings():
    assert warnings_for(Manifest.model_validate(BASE)) == []
