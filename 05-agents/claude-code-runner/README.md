# Claude Code Runner

Clones a project repo, runs Claude Code non-interactively to build the project
from its `CLAUDE.md`, then opens a draft PR for Gate 3 review.

## Prerequisites

- `gh` CLI authenticated (`gh auth login`)
- `claude` CLI installed and authenticated
- `python3` on PATH (JSON parsing, and the Claude Code guard hook)
- Gate 2 approved: `{LOCAL_STORAGE_PATH}/{project_id}/architecture/architecture-approved.json` exists
- `LOCAL_STORAGE_PATH` set (defaults to `/tmp/ade-data`)

## Usage

```bash
python run.py <project_id> [<github_repo_url>]
./run.sh <project_id> <github_repo_url>
```

| Variable | Default | Meaning |
|---|---|---|
| `ADE_STACK` | `python-fastapi` | Kit under `03-claude-md/project-kit/stacks/` |
| `ADE_MAX_BUDGET_USD` | `20` | Spend cap for the Claude Code session |
| `ADE_TIMEOUT_SECONDS` | `3600` | Wall-clock limit (needs `timeout` on PATH) |

## What it does

1. Stops unless Gate 2 is approved and the stack kit exists.
2. Clones the repo into `/tmp/ade-scaffold-<project_id>` and creates `ade/initial-scaffold`.
3. Copies the approved `CLAUDE.md` in if the repo lacks one, and installs the
   Claude Code kit (`03-claude-md/project-kit`) into `.claude/`.
4. Runs `claude -p` with `--permission-mode dontAsk`, the stack settings, a
   budget cap and a timeout. Claude may only use allow-listed tools. Deny rules
   and a guard hook block `.env` files, cloud CLIs, `git push`, `gh` and
   network calls. It never runs with `--dangerously-skip-permissions`.
5. Saves the run result (turns, cost, error flag) to
   `{storage}/{project_id}/claude-code-run.json`. Stops without committing if
   the run failed.
6. Refuses to commit if any real `.env` file was created, or if Claude changed
   `.github/`, `infra/`, `deploy.yaml`, the kit in `.claude/` or `CLAUDE.md`.
7. Commits, pushes and opens a **draft** PR that reports the run cost and the
   number of entries in `OPEN_QUESTIONS.md`.

## Gate 3

1. Get every entry in `OPEN_QUESTIONS.md` answered and the code updated.
2. Review the code against `CLAUDE.md`, run `docker compose up` and `pytest`.
3. Review `DECISIONS.md`.
4. Mark the PR ready, approve and merge.

## Known limits

- It still runs on the operator's machine with the operator's `gh` and git
  credentials in reach of the shell. The guard hook blocks the obvious paths,
  not all of them. Moving it to `anthropics/claude-code-action` on a GitHub
  runner is the next step (see `docs/PENDING.md`).
- If `python3` is missing, the hook fails open; the deny rules still apply.
