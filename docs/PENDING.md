# ADE — pending work, prioritised

Updated 2026-12-03. Finding IDs (C1, H3, ...) refer to `docs/REANALYSIS.md`.
Effort: S = under a day, M = 2–5 days, L = 1–3 weeks.
Owner "You" means only the repo owner can do it (accounts, keys, decisions).

## Done on 2026-12-03 (not committed)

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

## P0 — today

| # | Item | Ref | Owner | Effort |
|---|---|---|---|---|
| 1 | Rotate the Anthropic key. Then blank the value in `05-agents/architecture-agent/.env.production.example` and delete its line in `.gitignore` | C1 | You | S |
| 2 | Make the GitHub repo private (checked 2026-12-03: `exoticaitsolutions/exotica-delivery-engine` is **public**) | C2 | You | S |
| 3 | ~~Confirm the GitHub org~~ Done 2026-12-03: org is `exoticaitsolutions`; `exotica-it` references in `04-devops/github-workflows/*.yml` and `ADE-CONTEXT.md` replaced (`@main` → `@master`, the real default branch). Pinning to a SHA stays in item 14 | C3 | — | — |

## P1 — this week

| # | Item | Ref | Owner | Effort |
|---|---|---|---|---|
| 4 | Stop tracking committed `.env` files (`git rm --cached` on the 5 tracked `.env` files); re-save template `.env.example` files as UTF-8; add `aiosqlite` to template dev requirements. Teammates then create `.env` from the example | M7 | Claude | S |
| 5 | Commit Week 2 code and today's changes on `rohit_dev` (4 local commits not yet pushed) and push; open a PR into `master` | H7 | Claude, after 1–2 | S |
| 6 | Protect `master`: require PR and passing checks. Enable Dependabot security updates | M6 | You | S |
| 7 | CI for the ADE repo: per-service `pytest`, gitleaks, `pip-audit` | M6 | Claude | S–M |
| 8 | Gate 1 refuses approval while high-impact `open_questions` are unanswered | H5 | Claude | S–M |
| 9 | Gates, short-term fix: bind to `127.0.0.1`, explicit CORS origins, API token, `approved_by` taken from the token, approval cleared when the PRD is edited | C4, H3 | Claude | M |
| 10 | LLM hygiene: correct Haiku pricing, fail instead of saving on `max_tokens`, mocks only in tests | M1, M2 | Claude | S |
| 11 | Trial the new runner once on a throwaway repo with `ADE_MAX_BUDGET_USD=2`, to confirm the CLI flags and hook on a real run | — | You (calls live services) | S |

## P2 — next 2–4 weeks

| # | Item | Ref | Owner | Effort |
|---|---|---|---|---|
| 12 | Move the runner to `anthropics/claude-code-action` on a GitHub runner, reusing the project kit; no local credentials in reach | C5 | Claude | M |
| 13 | Rewrite the client AWS role: OIDC trust per repo and environment, separate plan and apply roles, no `iam:*` or secrets on `*` | C6 | Claude, you test in AWS | M–L |
| 14 | Rewrite deploy workflows: correct location, OIDC credentials, actions pinned by SHA, `plan` then Environment approval then `apply` | H1, H2, C3 | Claude | M–L |
| 15 | Terraform modules with per-client remote state and locking; DB migration step with a rollback plan | H2 | Claude | L |
| 16 | Client data handling: retention and deletion rules, S3 lifecycle and KMS, statement to clients about LLM processing | H6 | You decide, Claude drafts | M |
| 17 | Prompt evaluation set from 5–10 past projects; run it before switching prompt versions (includes checking architecture prompt v2) | M5 | Claude builds, you approve spend | M |
| 18 | Upload hardening (streamed size cap, type check) and `AsyncAnthropic` with idempotency | M3, M4 | Claude | S |
| 19 | Spec Kit prototype on one past project, compared against requirements-agent and architecture-agent output | §5.3 | Claude | M |

## P3 — later

| # | Item | Ref | Owner | Effort |
|---|---|---|---|---|
| 20 | Package `03-claude-md/project-kit` as a Claude Code plugin; add a `nextjs-frontend` stack kit | §5.2 | Claude | M |
| 21 | Retire devops-brain; drop the n8n and Streamlit plans in favour of GitHub events and PR gates | M8, H4 | You decide | S |
| 22 | Tests for documents-agent; shared library for storage, config and logging | M6, L1 | Claude | M |
| 23 | Bring `ADE-CONTEXT.md` and the roadmap checklist in line with what the code does | L2 | Claude | S |
