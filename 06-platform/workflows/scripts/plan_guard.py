"""Fail a Terraform plan that deletes or replaces a resource holding data or traffic.

Copied into generated repos as .github/scripts/plan_guard.py.

Usage:
    terraform show -json tfplan > plan.json
    python plan_guard.py plan.json [--allow-destroy] [--summary FILE]

Exit codes: 0 = no critical deletes (or allowed), 1 = critical deletes found,
2 = the plan file could not be read.
"""

import argparse
import json
import sys
from pathlib import Path

# Deleting or replacing these loses data, breaks the network or drops traffic.
CRITICAL_TYPES = frozenset(
    {
        "aws_db_instance",
        "aws_rds_cluster",
        "aws_dynamodb_table",
        "aws_s3_bucket",
        "aws_efs_file_system",
        "aws_vpc",
        "aws_subnet",
        "aws_nat_gateway",
        "aws_lb",
        "aws_ecr_repository",
        "aws_kms_key",
        "aws_secretsmanager_secret",
        "aws_route53_zone",
        "aws_cloudfront_distribution",
        "aws_sqs_queue",
    }
)


def critical_deletes(plan: dict) -> list[dict]:
    """Return critical resources the plan deletes, including replacements."""
    found = []
    for change in plan.get("resource_changes", []):
        if change.get("mode") != "managed" or change.get("type") not in CRITICAL_TYPES:
            continue
        actions = change.get("change", {}).get("actions", [])
        if "delete" not in actions:
            continue
        found.append(
            {
                "address": change.get("address", "?"),
                "type": change["type"],
                "action": "replace" if "create" in actions else "delete",
            }
        )
    return found


def render(found: list[dict], allowed: bool) -> str:
    if not found:
        return "### Plan guard\nNo critical resources deleted or replaced.\n"
    verdict = "allowed by `allow_destroy`" if allowed else "**blocked**"
    lines = [f"### Plan guard: {len(found)} critical delete(s), {verdict}", ""]
    lines += [f"- `{item['address']}` ({item['action']})" for item in found]
    if not allowed:
        lines += [
            "",
            "If this is intended, re-run the deploy workflow with `allow_destroy` checked.",
        ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("plan_json", type=Path)
    parser.add_argument("--allow-destroy", action="store_true")
    parser.add_argument("--summary", type=Path, help="append a Markdown report to this file")
    args = parser.parse_args(argv)

    try:
        plan = json.loads(args.plan_json.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        print(f"plan guard: cannot read {args.plan_json}: {err}", file=sys.stderr)
        return 2

    found = critical_deletes(plan)
    report = render(found, args.allow_destroy)
    print(report)
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as handle:
            handle.write(report)
    return 1 if found and not args.allow_destroy else 0


if __name__ == "__main__":
    sys.exit(main())
