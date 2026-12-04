# Exotica ADE — notes for Claude Code

Exotica's Autonomous Delivery Engine turns a client discovery call into a
deployed AWS product. Meeting notes become a PRD, then an architecture and a
project `CLAUDE.md`, then Claude Code builds the project and GitHub Actions
deploys it. A person approves each stage.

Longer background: `ADE-CONTEXT.md` (partly out of date). Current assessment:
`docs/REANALYSIS.md`. Prioritised work: `docs/PENDING.md`.

## Layout

| Path | What |
|---|---|
| `01-prompts/` | LLM prompts, one file per version (`<name>-v<N>-<date>.md`) |
| `02-templates/` | Starter projects: python-fastapi, nextjs-frontend, scraper-pipeline |
| `03-claude-md/CLAUDE.md.master-template` | Brief that the architecture agent fills for each project |
| `03-claude-md/project-kit/` | Claude Code settings, hook and skills copied into every generated project |
| `04-devops/github-workflows/` | Superseded by `06-platform/` (kept for reference) |
| `06-platform/` | DevOps standard: `deploy.yaml` validator, Terraform modules, CI/deploy workflow templates, client account bootstrap (ADR 0001) |
| `05-agents/<service>/` | FastAPI services, one per pipeline stage |
| `05-agents/claude-code-runner/` | Clones a project repo, runs Claude Code with the kit, opens a draft PR |
| `07-aws-setup/` | Old cross-account role with `iam:*`; superseded by `06-platform/bootstrap/client-account.yaml`. Don't send it to clients |

Services and ports: meeting-processor 8001, requirements-agent 8002,
architecture-agent 8003, devops-brain 8004, documents-agent 8005. Each stores
per-project files under `LOCAL_STORAGE_PATH/<project_id>/` (S3 when unset).

## Commands

- Unit tests for one service, offline: `cd 05-agents/<service> && pytest -q`.
  Tests can't reach Anthropic, AWS or n8n: each `tests/conftest.py` blanks the
  key, sets dummy AWS credentials and a temporary storage folder first.
- `make local` / `make down` start and stop all services with Docker.
- Every service endpoint except `/health` needs a bearer token whose hash is
  in `ADE_API_TOKENS`. Gate approvals send the `content_sha256` from the GET.
- `05-agents/shared/ade_common.py` is copied into each service: edit it there,
  then run `python 05-agents/shared/sync.py` (CI checks the copies match).
- `make test` runs `05-agents/test_e2e.py` against running services. With a
  real API key it calls Claude and costs money; ask before running it.

## Rules

- Never read, print or edit `.env` files (except `*.example`). Settings deny
  it; don't work around that with shell commands.
- Don't run `05-agents/claude-code-runner/run.sh`, `terraform apply` or
  anything that calls AWS, Slack, n8n or GitHub write APIs unless the user asks
  in this session.
- Prompts are versioned: to change one, add a new `-v<N+1>-<date>.md` file and
  point the service's `prompt_loader.py` at it; keep the old file.
- Changing the project kit changes every future generated project. Keep the
  guard hook's behaviour covered: pipe sample commands into
  `03-claude-md/project-kit/base/.claude/hooks/guard_bash.py` and check the
  exit code (2 = blocked).
- `05-agents/ade-data/` holds real client transcripts. Never commit it or copy
  it into prompts, docs or tests.
