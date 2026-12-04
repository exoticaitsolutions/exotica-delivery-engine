# ADE — pending work, prioritised

Updated 2026-12-04. Finding IDs (C1, H3, ...) refer to `docs/REANALYSIS.md`.
Effort: S = under a day, M = 2–5 days, L = 1–3 weeks.
Owner "You" means only the repo owner can do it (accounts, keys, decisions).

## Done on 2026-12-03

- `.gitignore`: real `.env` files, `05-agents/ade-data/` and the flagged
  `.env.production.example` are ignored; only `*.example` files are committable.
- Root `CLAUDE.md` and `.claude/settings.json` for working on ADE itself
  (deny `.env` reads, the runner and `terraform apply`).
- `03-claude-md/project-kit/`: settings, guard hook and skills copied into
  every generated project (`open-questions`, `fastapi-endpoint`,
  `alembic-migration`). Hook tested against 20 sample commands.
- Runner: no `--dangerously-skip-permissions`. It now uses `dontAsk` with an
  allow-list, a budget cap and a timeout, requires Gate 2 approval, validates
  `project_id`, refuses to commit `.env` files, logs cost and opens a draft PR.
- "Do not ask questions" replaced by the open-questions rule in the CLAUDE.md
  template, the runner prompt, a new prompt
  `01-prompts/architecture-generation-v2-2026-12-03.md` and its embedded copy.
  Architecture-agent tests pass (5/5).

## Done on 2026-12-04: guardrails (see `06-platform/README.md` → Guardrails)

- Bootstrap plan roles: prod and staging no longer trust pull requests; all
  plan roles deny data reads (secrets, parameters, objects outside the state
  bucket, table items, log lines, queue messages, image layers).
- Plan guard (`06-platform/workflows/scripts/plan_guard.py`, 13 tests): deploy
  stops on a plan that deletes or replaces critical resources unless run with
  `allow_destroy`; PR CI shows it as a warning.
- `CODEOWNERS` template and a `protected-paths` CI job (fails on `ade/*`
  branches).
- Runner: branch renamed `ade/initial-scaffold`; refuses to commit changes to
  `.github/`, `infra/`, `deploy.yaml`, the kit or `CLAUDE.md` (tested on 8 cases).

## Done on 2026-12-04: gates, LLM hygiene, CI, dependencies

- Dependencies upgraded for known vulnerabilities (starlette via FastAPI
  0.115 → 0.165, python-multipart, pdfplumber/pdfminer, pytest) in all
  services and both Python templates; `pip-audit` now clean. Services moved to
  lifespan handlers.
- Service tests: 26 → 64, offline by construction. Template: 26 tests, 98%.
- `test_e2e.py` needs `ADE_API_TOKEN`; it accepts open-question assumptions
  automatically (E2E only) and approves by hash.

## P0 — today

| # | Item | Ref | Owner | Effort |
|---|---|---|---|---|
| 1 | Rotate the Anthropic key. Then blank the value in `05-agents/architecture-agent/.env.production.example` and delete its line in `.gitignore` | C1 | You | S |
| 2 | Make the GitHub repo private (checked 2026-12-03: `exoticaitsolutions/exotica-delivery-engine` is **public**) | C2 | You | S |
| 3 | ~~Confirm the GitHub org~~ Done 2026-12-03: org is `exoticaitsolutions`; `exotica-it` references in `04-devops/github-workflows/*.yml` and `ADE-CONTEXT.md` replaced (`@main` → `@master`, the real default branch). Pinning to a SHA stays in item 14 | C3 | — | — |

## P1 — this week

| # | Item | Ref | Owner | Effort |
|---|---|---|---|---|
| 4 | ~~Stop tracking `.env` files, UTF-8 examples, `aiosqlite`~~ Done 2026-12-04: no real `.env` is tracked (history cleanup), 4 example files re-saved as UTF-8, `aiosqlite` in dev requirements | M7 | — | — |
| 5 | Commit Week 2 code and today's changes on `rohit_dev` (4 local commits not yet pushed) and push; open a PR into `master` | H7 | Claude, after 1–2 | S |
| 6 | Protect `master`: require PR and passing checks. Enable Dependabot security updates | M6 | You | S |
| 7 | ~~CI for the ADE repo~~ Done 2026-12-04: `agents-ci.yml` (shared-module copy check, tests per service, template lint/tests/coverage, `pip-audit`) and `secrets-scan.yml` (gitleaks, full history). Not yet run on GitHub | M6 | — | — |
| 8 | ~~Gate 1 and open questions~~ Done 2026-12-04: approval refused while any open question has no answer or explicitly accepted assumption; new endpoint to resolve them | H5 | — | — |
| 9 | ~~Gates short-term fix~~ Done 2026-12-04: token auth on every endpoint except `/health` (hashed tokens, fails closed), approver taken from the token, CORS empty by default, ports bound to `127.0.0.1`, edits make approvals stale | C4, H3 | — | — |
| 10 | ~~LLM hygiene~~ Done 2026-12-04: price table (Haiku 4.5 was costed 4x too low), truncated or refused output fails instead of saving, mock output only with `ADE_ALLOW_MOCK_LLM=true`, no silent fallback to uncleaned transcripts, loguru `diagnose` off | M1, M2 | — | — |
| 11a | ~~Approvals bound to content~~ Done 2026-12-04: Gate 1, Gate 2, SOW and HLR approvals carry the reviewed `content_sha256`; architecture and documents build only from a still-current Gate 1 snapshot; the runner refuses a `CLAUDE.md` that differs from the Gate 2 hash | Guardrail 2, H3 | — | — |
| 11 | Trial the new runner once on a throwaway repo with `ADE_MAX_BUDGET_USD=2`, to confirm the CLI flags and hook on a real run | — | You (calls live services) | S |

## P2 — next 2–4 weeks

| # | Item | Ref | Owner | Effort |
|---|---|---|---|---|
| 12 | Move the runner to `anthropics/claude-code-action` on a GitHub runner, reusing the project kit; no local credentials in reach | C5 | Claude | M |
| 13 | ~~Client AWS role~~ Done 2026-12-04 as `06-platform/bootstrap/client-account.yaml` (OIDC, plan/apply roles, state bucket; cfn-lint clean). **Still needed:** deploy it once in a sandbox account | C6 | You test in AWS | S |
| 14 | ~~Deploy workflows~~ v0.1 done 2026-12-04: `06-platform/workflows/` (SHA-pinned, OIDC, plan → approval → apply, migrations, promote image). Not yet run on GitHub | H1, H2, C3 | — | — |
| 15 | Terraform: `network`, `ecs_cluster`, `ecs_service`, `rds_postgres`, `observability` done 2026-12-04 (validate passes). Next: `static_site`, `ecs_scheduled_task`, `s3_bucket`, `sqs_queue`, then `lambda_*` | H2 | Claude | M |
| 15a | First real deploy of `06-platform/examples/backend-api` to a sandbox AWS account (dev, then prod with approval); fix what breaks | ADR 0001 | You + Claude | S–M |
| 15b | Generator: `deploy.yaml` → `infra/` + workflows; architecture agent emits `deploy.yaml` instead of `compute.model` | ADR 0001 | Claude | M |
| 15c | ~~FastAPI template fits the platform~~ Done 2026-12-04: URL built from `DB_*` (password escaped), reads `APP_ENV`/`LOG_FORMAT`, JSON logs actually configured, request IDs, errors hide details, `/health` (process) vs `/ready` (database, 503), refuses unsafe prod settings, test tools out of the image, ruff + coverage + pre-commit config, missing `script.py.mako` added (also scraper). 26 tests, 98% coverage | — | — | — |
| 16 | Client data handling: retention and deletion rules, S3 lifecycle and KMS, statement to clients about LLM processing | H6 | You decide, Claude drafts | M |
| 17 | Prompt evaluation set from 5–10 past projects; run it before switching prompt versions (includes checking architecture prompt v2) | M5 | Claude builds, you approve spend | M |
| 18 | Upload hardening (streamed size cap, type check) and `AsyncAnthropic` with idempotency | M3, M4 | Claude | S |
| 18a | Separate data from instructions: delimit transcripts in prompts, each PRD requirement carries a `source_quote`, Gate 1 shows it; generated `CLAUDE.md` filled field by field from the template | Guardrail 3 | Claude | M |
| 18b | Dependency allow-list per stack kit, hashed lock files; CI fails on unlisted packages | Guardrail 5 | Claude | S–M |
| 18c | Append-only audit log per project (approver, hash, prompt version, model, cost, deployed commit) and a kill switch that stops runner and deploys | Guardrail 8 | Claude | M |
| 18d | Dev plan role: custom OIDC subject with `job_workflow_ref` so only a pinned reusable workflow can plan from a PR | Guardrail 1 | Claude, you apply org setting | S |
| 19 | Spec Kit prototype on one past project, compared against requirements-agent and architecture-agent output | §5.3 | Claude | M |

## P3 — later

| # | Item | Ref | Owner | Effort |
|---|---|---|---|---|
| 20 | Package `03-claude-md/project-kit` as a Claude Code plugin; add a `nextjs-frontend` stack kit | §5.2 | Claude | M |
| 21 | Retire devops-brain; drop the n8n and Streamlit plans in favour of GitHub events and PR gates | M8, H4 | You decide | S |
| 22 | Tests for documents-agent; shared library for storage, config and logging | M6, L1 | Claude | M |
| 23 | Bring `ADE-CONTEXT.md` and the roadmap checklist in line with what the code does | L2 | Claude | S |
