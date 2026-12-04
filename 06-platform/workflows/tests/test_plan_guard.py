import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from plan_guard import critical_deletes, main  # noqa: E402


def change(address: str, rtype: str, actions: list[str], mode: str = "managed") -> dict:
    return {"address": address, "type": rtype, "mode": mode, "change": {"actions": actions}}


@pytest.mark.parametrize(
    ("actions", "expected"),
    [
        (["delete"], "delete"),
        (["delete", "create"], "replace"),
        (["create", "delete"], "replace"),
    ],
)
def test_flags_delete_and_replace_of_critical_resource(actions, expected):
    plan = {"resource_changes": [change("module.db.aws_db_instance.this", "aws_db_instance", actions)]}
    assert critical_deletes(plan) == [
        {"address": "module.db.aws_db_instance.this", "type": "aws_db_instance", "action": expected}
    ]


@pytest.mark.parametrize("actions", [["create"], ["update"], ["no-op"], ["read"]])
def test_ignores_non_destructive_actions(actions):
    plan = {"resource_changes": [change("aws_vpc.main", "aws_vpc", actions)]}
    assert critical_deletes(plan) == []


def test_ignores_non_critical_types_and_data_sources():
    plan = {
        "resource_changes": [
            change("aws_ecs_task_definition.api", "aws_ecs_task_definition", ["delete", "create"]),
            change("data.aws_vpc.x", "aws_vpc", ["delete"], mode="data"),
        ]
    }
    assert critical_deletes(plan) == []


def test_empty_plan_has_no_findings():
    assert critical_deletes({}) == []


def write_plan(tmp_path: Path, changes: list[dict]) -> Path:
    path = tmp_path / "plan.json"
    path.write_text(json.dumps({"resource_changes": changes}), encoding="utf-8")
    return path


def test_main_blocks_without_allow_flag(tmp_path):
    plan = write_plan(tmp_path, [change("aws_s3_bucket.files", "aws_s3_bucket", ["delete"])])
    summary = tmp_path / "summary.md"
    assert main([str(plan), "--summary", str(summary)]) == 1
    assert "blocked" in summary.read_text(encoding="utf-8")


def test_main_allows_with_flag(tmp_path):
    plan = write_plan(tmp_path, [change("aws_s3_bucket.files", "aws_s3_bucket", ["delete"])])
    assert main([str(plan), "--allow-destroy"]) == 0


def test_main_passes_safe_plan(tmp_path):
    plan = write_plan(tmp_path, [change("aws_vpc.main", "aws_vpc", ["update"])])
    assert main([str(plan)]) == 0


def test_main_reports_unreadable_plan(tmp_path):
    assert main([str(tmp_path / "missing.json")]) == 2
