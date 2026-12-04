"""
PreToolUse hook for the Bash tool.

Blocks shell commands an unattended Claude Code session must never run:
reading real .env files, cloud and infra CLIs, pushing, and outbound HTTP.
Permission rules in settings.json cover the file tools; this covers the shell,
where a prefix rule like Bash(cat:*) can't tell `cat README.md` from `cat .env`.

Protocol: Claude Code sends the tool call as JSON on stdin. Exit 2 blocks the
call and shows stderr to Claude; exit 0 lets it through.
"""

from __future__ import annotations

import json
import re
import sys

BLOCK_EXIT_CODE = 2

# Real env files (.env, .env.local, .env.production, ...) but not *.example.
ENV_FILE = r"\.env(?:\.(?!example\b)[\w-]+)?(?![\w.-])"

BLOCKED_PATTERNS = [
    (ENV_FILE, "reads or writes a real .env file; use .env.example for variable names"),
    (r"\bterraform\s+(apply|destroy|import|state|taint|force-unlock)\b", "changes real infrastructure; that runs only in the deploy pipeline after approval"),
    (r"(^|[\s;&|(])aws\s", "calls the AWS CLI; this session has no cloud access"),
    (r"(^|[\s;&|(])gh\s", "calls the GitHub CLI; the runner handles commits, pushes and PRs"),
    (r"\bgit\s+(push|remote|config)\b", "changes git remotes or pushes; the runner handles that"),
    (r"(^|[\s;&|(])(curl|wget|nc|ncat|ssh|scp)\s", "makes an outbound network call"),
    (r"\b(printenv|env)\s*($|[;&|])", "prints environment variables, which may hold credentials"),
    (r"\.(aws|ssh|config/gh)\b", "touches a credentials directory"),
    (r"--dangerously-skip-permissions|bypassPermissions", "tries to disable permission checks"),
]


def find_violation(command: str) -> str | None:
    """Return the reason the command is blocked, or None if it is allowed."""
    for pattern, reason in BLOCKED_PATTERNS:
        if re.search(pattern, command):
            return reason
    return None


def main() -> int:
    """Read the hook payload from stdin and decide whether to block."""
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("guard_bash: could not parse hook input; blocking to be safe", file=sys.stderr)
        return BLOCK_EXIT_CODE

    command = payload.get("tool_input", {}).get("command", "")
    reason = find_violation(command)
    if reason is None:
        return 0

    print(f"Blocked by project policy: this command {reason}.", file=sys.stderr)
    print("If the task truly needs it, record it in OPEN_QUESTIONS.md and continue with the rest.", file=sys.stderr)
    return BLOCK_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
