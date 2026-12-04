# ADE Re-analysis: repository vs. roadmap v2

**Date:** 2026-12-03
**Branch analysed:** `rohit_dev` working tree, including uncommitted and untracked files
**Baseline:** `Exotica_ADE_Build_Roadmap_v2_Week1Updated.docx`. `docs/ADE_ROADMAP.md` does not exist; the owner confirmed the v2 docx as the baseline.
**Goal under review:** a reusable agentic delivery factory for any new project, running requirements → specification → architecture → planning → build → QA → security → release → operate, with human approval gates and code on GitHub.

**Labels.** Every claim is tagged:

| Tag | Meaning |
|---|---|
| **[F] FACT** | Verified in code, command output or official docs. Evidence is given. |
| **[J] JUDGMENT** | My assessment, drawn from facts. |
| **[U] UNKNOWN** | Not verifiable from here. |

**Method and limits:**
- I read the code and ran each service's tests offline. Tests ran with no API key, webhooks disabled, AWS credentials pointed at a nonexistent file, outbound HTTP sent to a dead proxy, and scratch storage.
- I ran a secret scan of git history and the working tree that prints locations only, never values.
- I made read-only `gh api` calls and read public documentation (GitHub Actions, Claude Code, Spec Kit, Anthropic pricing).
- I did not run: `docker compose`, `test_e2e.py`, the Claude Code runner, Terraform, or any AWS, Slack or n8n call.
- I did not open `.env` files. One attempt to fingerprint keys across the gitignored `.env.*` overlays was blocked by policy, so whether the exposed key is the live production key is **[U]**.

---

## 1. Executive summary

1. **The roadmap's checkmarks overstate progress.**
   - **[F]** About 9 months after the "4-week" plan, Weeks 3 and 4 have no code: no Terraform, n8n, dashboard, Mode 1 (audio) or Mode 3 (live recording).
   - **[F]** Week 2 exists only as **untracked files**, about 4,184 lines (`git status`).
   - **[F]** On GitHub, `master` holds only the initial commit (`34de9b4`). `rohit_dev` is 4 commits ahead of its remote.
   - **[J]** The demonstrably working part is Week 1's "MOM in → PRD JSON out": 2 real runs are logged in `05-agents/ade-data/`.

2. **Five things need action this week, before any feature work.**
   - **[F]** An Anthropic-key-shaped string sits in `05-agents/architecture-agent/.env.production.example:4`. That file is not gitignored and would be committed by the next `git add -A`.
   - **[F]** The repository is **public** (`gh api repos/...` → `"visibility":"public"`), though the roadmap calls it private and is marked "Internal Confidential".
   - **[F]** Reusable workflows are referenced from the `exotica-it` GitHub org, which **does not exist** (HTTP 404). **[J]** Anyone can register it.
   - **[F]** Every approval gate is an unauthenticated HTTP POST. Services bind on all interfaces with `CORS allow_origins=["*"]`.
   - **[F]** The Claude Code runner executes `claude --dangerously-skip-permissions` on the operator's machine. **[J]** Untrusted text from a client upload flows into the prompt that drives it.

3. **The deploy path cannot work as written.**
   - **[F]** The reusable workflows are in the wrong directory and have no AWS credential source.
   - **[F]** They use the `secrets` context where GitHub doesn't allow it.
   - **[F]** The health-check job reads a directory it never checked out.
   - **[F]** They depend on Terraform modules that don't exist.
   - **[F]** The client IAM role permits privilege escalation to admin.

4. **The architecture is heavier than the problem.**
   - **[J]** Five FastAPI services, plus a planned n8n and Streamlit, re-implement what GitHub already provides: storage, approvals, audit, orchestration and dashboards. They do it with less security than GitHub has by default.
   - **[F]** Claude Code GitHub Actions now covers the "run Claude Code on a repo" step (code.claude.com/docs/en/github-actions).
   - **[F]** GitHub Spec Kit supports Claude Code (`specify init <project> --integration claude`) and covers specify → plan → tasks → implement.

5. **Recommendation [J]:**
   - Stop adding services.
   - Make **GitHub the system of record and the gate mechanism**: specs as Markdown in the project repo, gates as PR approvals and protected Environments, orchestration as Actions.
   - Keep two pieces of custom code: a hardened intake (meeting-processor) and the documents agent.
   - Replace the runner with `anthropics/claude-code-action`.
   - Drop DevOps Brain, n8n and Streamlit.
   - Then build the missing parts, which are the real work: OIDC-based deploy, Terraform modules, and evaluation of prompts and outputs.

---

## 2. Status table: roadmap items vs. code

Status values: **working**, **partial**, **stub**, **missing**, **built differently**.

### Week 1: foundation, Mode 2 (MOM upload), Gate 1

| # | Item | Roadmap mark | Actual | Evidence |
|---|---|---|---|---|
| 1 | Repo, folders, ADE-CONTEXT.md | ✅ | working | [F] commit `16b581e`. Remote `exoticaitsolutions/exotica-delivery-engine`, public |
| 2 | ExoticaDeployRole CloudFormation | ✅ (untested) | partial | [F] `07-aws-setup/client-deploy-role.json`. See finding C6. [U] never assumed in a real account |
| 3 | setup-instructions.md | ✅ | partial | [F] exists, 148 lines. Line 15 says "the external ID ensures only Exotica can trigger it". [J] Misleading: the trust is Exotica's account `:root` (`client-deploy-role.json:37`) and the ID is a guessable `exotica-{client}` |
| 4 | python-fastapi template | ✅ (compose untested) | partial | [F] tests fail at collection: `UnicodeDecodeError` in the dotenv loader. The tracked `02-templates/python-fastapi/.env` isn't UTF-8 (byte 21). `aiosqlite` is used in `tests/conftest.py:13` but missing from `requirements.txt` |
| 5 | nextjs-frontend template | ✅ | partial | [F] no tests and no `test` script in `package.json`. Same non-UTF-8 `.env` |
| 6 | scraper-pipeline template | ✅ | unverified | [F] `tests/test_scraper.py` exists. Not run (needs Playwright). Same `.env` issue |
| 7 | Requirements prompt, 5+ refinement cycles | ⌛ | partial | [F] prompt exists. Only 2 real extraction calls are logged (`ade-data/*/llm-calls.jsonl`). No evaluation set |
| 8 | Master CLAUDE.md template | ✅ | file only | [F] `03-claude-md/CLAUDE.md.master-template`. [U] "test with Claude Code, count corrections": no evidence |
| 9 | Architecture prompt → infra-spec | ✅ | unproven | [F] parser unit test passes. None of the 10 local projects has an `architecture/` folder |
| 10 | Meeting Processor (Mode 2) | ✅ | working, with defects | [F] 11 tests pass, 72% coverage. Findings M4 and H6 |
| 11 | Requirements Agent, Gate 1, edit, LLM log | ✅ | partial | [F] 6 tests pass, 65% coverage. Findings C4, H3 and M2 |
| 12 | `test_e2e.py` run | ⌛ | not run | Requires live services and an API key; excluded by scope |

### Week 2: architecture, runner, DevOps, CI/CD, Mode 1

| # | Item | Actual | Evidence |
|---|---|---|---|
| 13 | Mode 1 audio (Whisper) | missing | [F] only `WHISPER_MODE` config (`meeting-processor/app/core/config.py:49`) |
| 14 | Architecture Agent and Gate 2 | partial, **untracked** | [F] endpoints exist (`architecture.py:29-76`). 5 tests pass. Service coverage is 17% |
| 15 | Create GitHub repo, commit CLAUDE.md | missing | [F] no `gh`, `subprocess` or GitHub API call in any service |
| 16 | Template selection by project type | built differently | [F] the type is only injected into the prompt (`architecture_service.py:22-35`). It maps to a `fullstack` template that doesn't exist |
| 17 | Claude Code Runner | stub, **untracked** | [F] `run.sh` is manual and needs a repo URL. Nothing triggers it. Bash with `/tmp` paths. See C5 |
| 18 | DevOps Brain `POST /analyse-repo` | built differently | [F] `POST /deployment-decision/{id}`. A deterministic lookup with no LLM, despite the docstring (`classifier_service.py:1-5`). It writes `source:"repo-scan"` but never scans a repo. No Dockerfile generation. Missing roadmap fields: account ID, CPU/memory, spot, secrets_list. Maps to `fullstack.yml`, which doesn't exist |
| 19 | Reusable workflows (python-api, scraper, frontend) | non-functional | See H1 |
| 20 | ai-agent.yml, fullstack.yml | missing | [F] |
| 21 | Assume-role works in GitHub Actions | cannot work | [F] no `id-token: write`, no access keys. The trust policy doesn't trust GitHub OIDC |
| 22 | Auto-rollback | partial | [F] rolls back to ECS task-definition revision −1 only (`python-api.yml:254-277`). No Terraform or database rollback |
| 23 | Slack on every deploy | broken | [F] `if: ... secrets.SLACK_WEBHOOK_URL != ''` (`python-api.yml:286`, `scraper-task.yml:197`, `frontend-static.yml:196`). GitHub's contexts table allows only `github, needs, vars, inputs` in `jobs.<id>.if` |

### Week 3: Terraform, cost, real end-to-end

| # | Item | Actual | Evidence |
|---|---|---|---|
| 24 | Terraform state bucket and lock table | missing | [F] no `.tf` files in the repo |
| 25 | 8 Terraform modules | missing | [F] `04-devops/` contains only `github-workflows/` |
| 26 | Full pipeline on real AWS | missing | [F] |
| 27 | Cost within 20%, tags, budget alerts | missing | [F] |

### Week 4: orchestration, dashboard, Mode 3, handoff

| # | Item | Actual | Evidence |
|---|---|---|---|
| 28 | n8n with 5 workflows | missing | [F] only optional outbound `GATE*_WEBHOOK_URL` posts (`requirements_service.py:115-119`, `architecture_service.py:214-217`). No workflow definitions |
| 29 | Streamlit dashboard | missing | [F] |
| 30 | Mode 3 live recording | missing | [F] |
| 31 | First client, runbook, Loom, team handoff | missing | [F] no runbook in the repo. [U] whether anything happened outside the repo |
| 32 | Budget alerts on all accounts | missing | [F] |

### Code not in the roadmap

| Item | Status | Evidence |
|---|---|---|
| documents-agent (SOW and HLR `.docx`, two approval endpoints) | partial, **untracked** | [F] 0 tests, 0% coverage. Returns mock content when no key is set (`claude_service.py:30-32`). Its approval gates nothing downstream |
| Multi-env config (`.env` + `.env.{ENVIRONMENT}`), `dev.sh`, Makefile | working | [F] `config.py:13-25` in each service |
| `05-agents/ade-data/` local project store | working | [F] gitignored. 10 projects, 2 Gate-1 approved, 0 with architecture output |
| 5 near-copies of `storage.py` | duplicated | [F] five different hashes for `*/app/core/storage.py` |

### Tests I ran (offline)

| Suite | Result | Coverage |
|---|---|---|
| meeting-processor | 11 passed | 72% |
| requirements-agent | 6 passed | 65% |
| architecture-agent | 5 passed | 53% (service logic 17%) |
| devops-brain | 4 passed | 66% |
| documents-agent | no tests | 0% |
| python-fastapi template | collection error | — |

[J] The passing tests mostly cover health checks, parsers and mock paths. The LLM-calling and gate code is largely untested: `extractor_service` 25%, `architecture_service` 17%, `requirements_service` 57%.

---

## 3. Phase 2: design-risk verification

### 3.1 Claude Code runner with `--dangerously-skip-permissions`

| Concern | Verdict | Evidence |
|---|---|---|
| Isolation | **none** | [F] `run.sh:47-57` clones into `/tmp` on the host and runs `claude --dangerously-skip-permissions`. [F, Claude Code docs] the sandbox is off by default, is not available on native Windows, and doesn't cover file tools, hooks or MCP. The development host here is Windows |
| Credentials | **full operator credentials in reach** | [J] the process inherits the operator's `gh` login, git credentials, `~/.aws`, and any `ANTHROPIC_API_KEY`. [F, docs] sandbox reads are allowed across most of the machine by default, including `~/.ssh` and `~/.aws/credentials` |
| Network | **unrestricted** | [F] no settings file or `allowedDomains` |
| Tool limits | **none** | [F] no `--allowedTools`, `--max-turns` or timeout |
| Spend limits | **none** | [F] no budget or turn cap. The cost isn't logged |
| Injection from uploads | **open path** | [F] upload text → `extractor_service.py:44-54` (raw interpolation, no delimiting) → PRD → `architecture_service.py:62-68` → CLAUDE.md → Claude Code with all permissions. [J] A crafted MOM can tell the build agent to read and exfiltrate credentials, or commit a backdoor. Gate 1 and Gate 2 human review are the only control, and they are unauthenticated |
| Output handling | **unsafe** | [F] `git add -A`, commit and push (`run.sh:81-90`) commits whatever Claude created, including any `.env`. [J] GitHub push protection (enabled, [F]) catches known key formats only |

**Fix (M, 2–3 days):**
- Run `anthropics/claude-code-action@v1` on an ephemeral GitHub-hosted runner, with `timeout-minutes`.
- Pass `claude_args: --max-turns N --allowedTools "Read,Edit,Write,Bash(pytest:*),Bash(git:*)"`.
- Use a sandbox settings file with `allowUnsandboxedCommands:false`, `strictAllowlist:true` and an `allowedDomains` limited to package registries.
- Give it no cloud credentials and a repo-scoped token.
- Put upload-derived text inside explicit data delimiters, and tell the model in its system prompt that this content is data, not instructions.

### 3.2 n8n gate sequencing: does each approval trigger the next stage?

**No [F].**
- Approvals write a JSON file and, only if `GATE*_WEBHOOK_URL` is set, fire a single 10-second `httpx.post` as a background task. Failures are logged and swallowed (`requirements_service.py:145-156`, `architecture_service.py:228-239`, `documents_service.py:174-185`).
- No n8n workflow exists. Nothing calls `/generate-architecture` after Gate 1, the runner after Gate 2, or DevOps Brain after Gate 3.
- [J] There is no retry, no outbox, and no "stuck" state. A dropped webhook silently stalls a project.

**Fix:** see section 5. Use GitHub events (PR merged, environment approved) as the trigger. They are durable, retried and audited.

### 3.3 Gates: authenticated, authorised, audited, non-bypassable, re-approval on edit?

| Property | Verdict | Evidence |
|---|---|---|
| Authenticated | **no** | [F] no auth dependency in any router (grep). Ports bind on all interfaces (`"8001:8001"` …). `allow_origins=["*"]` (`*/app/main.py:26`). [J] With wildcard CORS, any web page the operator opens can send approval POSTs to `localhost:800x` from their browser |
| Authorised | **no** | [F] `approved_by: str = "Rohitash"` defaults in the request body (`schemas/requirements.py:27`, `architecture.py:30`, `documents.py:29`). Anyone can claim to be anyone |
| Audited | **weak** | [F] one `*-approved.json`, overwritten on re-approval. Loguru line only. No append-only log, no identity, no content hash |
| Non-bypassable | **no** | [F] architecture reads `requirements-approved.json` (`architecture_service.py:53`), which can be created by any POST. DevOps Brain reads `infra-spec.json`, or falls back to **unapproved** `requirements.json`, without checking Gate 2 (`devops_service.py:34-65`). The runner reads `infra-spec.json` without checking Gate 2 (`run.sh:32`) |
| Edit forces re-approval | **no** | [F] `edit_requirements` overwrites `requirements.json` and leaves `requirements-approved.json` in place (`requirements_service.py:130-142`). `get_requirements` then reports `approved: true` on content that changed (`:72-79`). Partly mitigated [F]: architecture uses the frozen `requirements_snapshot` (`architecture_service.py:55`). The same issue exists for re-running `/generate-architecture` after Gate 2, which overwrites `CLAUDE.md` and `infra-spec.json` under an existing approval |
| Gate 3 (PR review) | **not enforced** | [F] `master` has no branch protection and no rulesets. There are 0 Environments (`gh api`). [J] For project repos the runner would create, protection is [U] |

**Fix (M):** move gates onto GitHub.
- Requirements and architecture become files in a PR, approved through CODEOWNERS-required reviews. Any edit dismisses stale approvals (a branch protection setting).
- Deploy approval is a protected `production` Environment with required reviewers.
- If the custom API is kept: add SSO or token auth, roles, bind to 127.0.0.1, an explicit CORS origin, and store `sha256(content)` in the approval. Downstream stages must verify the hash.

### 3.4 AWS cross-account role

| Concern | Verdict | Evidence |
|---|---|---|
| Trust principal | **too broad** | [F] `arn:aws:iam::${ExoticaAWSAccountId}:root` (`client-deploy-role.json:37`). Any principal in Exotica's account that holds `sts:AssumeRole` can assume every client's role |
| External ID | **present, not a secret** | [F] `exotica-${ClientName}` (`:44`), published in a public repo. [J] Acceptable for confused-deputy protection, but the setup doc oversells it as access control |
| Path from GitHub | **missing** | [F] workflows have no `id-token: write` and no keys. Nothing authenticates to Exotica's account first |
| Least privilege | **fails** | [F] `iam:CreateRole` + `AttachRolePolicy` + `PutRolePolicy` + `PassRole` on `"*"` (`:190-201`). [J] That is a privilege-escalation path to full admin of the client account. [F] Also `secretsmanager:GetSecretValue` on `*`, `s3:GetObject`/`DeleteObject` on `*` (all client buckets), and `rds:DeleteDBInstance`/`ecr:DeleteRepository` on `*` |
| Coverage | [J] probably insufficient for real Terraform | No `iam:CreateServiceLinkedRole`, `elasticloadbalancing:Modify*`, `ec2:DescribeNetworkInterfaces`, `logs:ListTagsLogGroup`, or the read APIs Terraform needs for refresh. Expect apply failures, followed by permission-widening under pressure |

**Fix (M):**
- Replace the trust with the client account's GitHub OIDC provider, conditioned on `token.actions.githubusercontent.com:sub = repo:<org>/<repo>:environment:production`.
- Use two roles: a read-only `plan` role and an `apply` role that only the protected Environment can use.
- Require `iam:PermissionsBoundary` on `CreateRole`/`PutRolePolicy`.
- Scope resources by name prefix (`arn:...:role/exo-*`) and `aws:ResourceTag/managed-by=exotica-ade`.
- Remove `GetSecretValue` on `*`.

### 3.5 Terraform: plan approval, per-client state, locking, rollback, migrations

| Concern | Verdict | Evidence |
|---|---|---|
| Human approval of plans | **no** | [F] `terraform plan -out=tfplan` then `apply -auto-approve tfplan` in the same job (`python-api.yml:166-175`, `scraper-task.yml:170-179`). The `environment:` key exists but no Environments are configured, so [J] there's no reviewer pause |
| State isolation per client | **undefined** | [F] no backend configuration anywhere. The roadmap plans one `exotica-terraform-state` bucket in Exotica's account, while the IAM policy grants DynamoDB lock access in the **client** account (`:262-270`). These contradict each other |
| Locking | **undefined** | [F] same as above |
| Rollback | **ECS only** | [F] previous task-definition revision. [J] It runs even when the failure came from the broken health-check job, so a successful deploy may be rolled back every time |
| Database migrations | **absent** | [F] no `alembic upgrade` step in any workflow. No down-migration or backup step. [J] A failed deploy after a destructive migration cannot be rolled back by reverting the task definition |

**Fix (L):**
- One state bucket and lock per client account, owned by the client: S3 native locking (`use_lockfile`) or DynamoDB.
- Split the jobs: `plan` posts the plan to the PR or job summary, and `apply` runs in a protected Environment.
- Run migrations as a separate one-off ECS task before the service update, with expand-and-contract rules in the CLAUDE.md template. Take an RDS snapshot before migrating.

### 3.6 Reusable workflows at `@main` and `secrets: inherit`

| Concern | Verdict | Evidence |
|---|---|---|
| Location | **wrong** | [F] files are in `04-devops/github-workflows/`. [F, GitHub docs] reusable workflows must be in `.github/workflows`, with no subdirectories |
| Owner | **non-existent org** | [F] references `exotica-it/exotica-delivery-engine/...@main` (`python-api.yml:8`, `run.sh:14`). `gh api orgs/exotica-it` → 404. The real org is `exoticaitsolutions` |
| `@main` | **unpinned, and the branch doesn't exist** | [F] the default branch is `master`. [F, GitHub docs] "Using the commit SHA is the safest option" |
| `secrets: inherit` | [J] **too broad once working** | [F, GitHub docs] inherit passes all caller secrets to the called workflow, same org or enterprise only. [J] Pass the three named secrets explicitly instead. Use `vars` for non-secret IDs such as the account ID and client name |
| Takeover risk | [J] **high** | Whoever registers `exotica-it` controls the code that client pipelines run. The same-org restriction on `inherit` limits secret leakage. The attacker still gets the job's `GITHUB_TOKEN` and any OIDC trust granted to the calling repo |

**Fix (S):**
- Move the workflows to `.github/workflows/` in a private or internal repo under `exoticaitsolutions`.
- Reference them by SHA (Dependabot can bump it).
- Use explicit `secrets:`.
- Register or squat the `exotica-it` org defensively, or remove every reference to it.

### 3.7 Unresolved requirements vs. "Do not ask questions"

- **[F]** The requirements prompt extracts `open_questions` with `impact` and `assumption_if_not_answered` (`requirements-extraction-v1…md:110-115`).
- **[F]** Nothing reads them. Gate 1 approves regardless (`requirements_service.py:90-127`).
- **[F]** The architecture prompt (`architecture-generation-v1…md:18,21`) and CLAUDE.md (`master-template:9,13`) tell the agent never to ask and to "choose the simpler option".
- **[J]** As a result, unresolved client questions turn into silent build decisions. They surface only in `DECISIONS.md` at Gate 3, after the code exists, when changes cost the most.
- **[J]** The SOW is generated from the same PRD, so commercial scope also includes unvalidated assumptions.

**Fix (S–M):**
- Gate 1 must reject approval while any `open_questions[].impact` is high and unanswered.
- Answered questions and accepted assumptions are written into the spec and the SOW.
- Keep "don't ask" only for the build stage. A build agent that hits a genuine spec gap should open an issue, not guess.
- Spec Kit's clarify step and constitution give this structure directly.

### 3.8 Uploads, secrets, client data retention, data recipients

| Concern | Verdict | Evidence |
|---|---|---|
| Upload size | weak | [F] `await mom_file.read()` loads the whole file before the 50 MB check (`meeting_service.py:33-35`, `config.py:45`) |
| Type checks | weak | [F] extension only. `.doc` is accepted, but python-docx can't parse it (`file_extractor.py:29`). No magic-byte check. No page or character cap before the LLM call |
| Path safety | weak | [F] `project_id` from the URL is used unvalidated in storage keys (`storage.py:14-15, 27`). [J] The risk is limited because FastAPI path parameters exclude `/`. Still, validate it against `^\d{4}-\d{2}-\d{2}-[0-9a-f]{8}$` |
| Secrets in repo | **bad** | [F] the key-pattern hit described in the executive summary. [F] 5 real `.env` files are tracked (`git ls-files`); the scan found no key patterns in history. [F] `.gitignore` ignores `.env.local` and `.env.production`, but not `.env.*.example`, the file that holds the hit |
| Retention and deletion | **none** | [F] no retention, deletion, lifecycle, encryption or PII code (grep across `05-agents`). Client MOMs persist in `05-agents/ade-data/` and S3 indefinitely |
| Encryption | default only | [F] `put_object` without SSE parameters (`storage.py:31-39`). [J] S3 default SSE-S3 applies. No KMS key, no per-client separation |
| Who receives client data | Anthropic (now). OpenAI and Slack (planned) | [F] all LLM calls go to the Anthropic API. The roadmap plans the OpenAI Whisper API for audio, Slack messages carrying project details, and Fireflies/Otter as a backup recorder. [U] whether clients are told this or DPAs exist |

**Fix (S–M):**
- Rotate the key now and broaden the ignore rule to `.env.*` with `!.env.*.example`. Remove real values from all `.example` files. Stop tracking `.env`.
- Add a gitleaks pre-commit hook and CI step.
- Write a one-page data-handling statement for the SOW: recipients, retention (for example, raw input deleted 90 days after Gate 1), region.
- Set an S3 lifecycle policy and a KMS key per environment.
- Stream uploads with a hard size cap before reading.

### 3.9 LLM output validation, retries, idempotency, cost logging, prompt evaluation

| Concern | Verdict | Evidence |
|---|---|---|
| Output validation | **minimal** | [F] PRD: `json.loads` plus brace slicing, no schema (`extractor_service.py:104-123`). Edit accepts any dict (`schemas/requirements.py:40-42`). Architecture checks 4 keys only (`response_parser.py:85`). [F, Anthropic docs] structured outputs (`output_config.format` / `messages.parse`) are available and unused |
| Truncation | **not handled** | [F] the architecture agent logs `stop_reason == "max_tokens"` as an error, then parses and saves anyway (`architecture_service.py:102-109`). Requirements doesn't check `stop_reason` |
| Retries and timeouts | SDK defaults only | [F] verified offline: `max_retries=2`, read timeout 600 s on `anthropic==0.40.0`. [F] the synchronous `anthropic.Anthropic` client is called inside `async def` handlers, which blocks the event loop for the whole call |
| Idempotency | **none** | [F] each POST regenerates, overwrites and re-bills. No request key, no "already generated" check |
| Cost logging | **wrong** | [F] Haiku is priced at $0.25/$1.25 per million tokens (`extractor_service.py:79`, `documents-agent/claude_service.py:64`). Current Haiku 4.5 pricing is **$1/$5**, so logged Haiku cost is understated 4×. Sonnet 4.6 at $3/$15 is correct. [F] `llm-calls.jsonl` is appended by read-then-rewrite, which isn't atomic and races on S3. [F] The runner's Claude Code spend isn't logged at all |
| Silent mocks | **dangerous** | [F] with no API key, requirements returns a mock PRD (`extractor_service.py:31-33`) and documents returns mock SOW/HLR content (`claude_service.py:30-32`). Both are approvable like real output |
| Model currency | [J] dated | `claude-haiku-4-5-20251001`, `claude-sonnet-4-6`. [F, Anthropic model table] newer generations exist (Haiku 5.5 at $0.10/$0.50, Sonnet 5.5 at $2/$10). Re-evaluate before tuning prompts further |
| Prompt evaluation | **none** | [F] no evaluation set, golden outputs or scoring script. Only 2 real extractions logged. The roadmap's "compare to what you actually built, 5+ cycles" hasn't been done |

**Fix (M):**
- Use structured outputs with the Pydantic models already in `schemas/`, the async client, explicit timeouts, and fail on `max_tokens`.
- Drop silent mocks outside tests.
- Load prices from config or a table keyed by model, and log `usage` verbatim.
- Write one JSONL line per call with `O_APPEND` locally, and one object per call on S3.
- Build an evaluation set of 5–10 past projects (MOM → the PRD you would sign off → the actual architecture) and score each prompt change against it.

---

## 4. Findings ranked by severity

Effort: **S** < 1 day · **M** 1–3 days · **L** 1–2 weeks.

| ID | Severity | Finding | Fix | Effort |
|---|---|---|---|---|
| C1 | Critical | [F] Anthropic-key-shaped value in non-ignored `architecture-agent/.env.production.example:4` | Rotate the key. Fix `.gitignore`. Add gitleaks pre-commit and CI | S |
| C2 | Critical | [F] Repo is public, with tracked `.env` files, internal context and a "confidential" roadmap | Make it private now. Decide later what, if anything, to open-source | S |
| C3 | Critical | [F] Workflows reference the non-existent `exotica-it` org at `@main`. [J] Org-name takeover means attacker code runs in client pipelines | Move to `.github/workflows` under the real org, pin SHA, explicit secrets, claim the name | S |
| C4 | Critical | [F] Gates have no auth, a free-text `approved_by`, bind on all interfaces, and use wildcard CORS | Move gates to GitHub, or add auth, roles, localhost binding and strict CORS | M |
| C5 | Critical | [F/J] Upload text → prompt → Claude Code with all permissions on a host holding the operator's credentials, with no limits | `claude-code-action` on an ephemeral runner, allowed tools, max turns, timeout, sandbox, no cloud credentials | M |
| C6 | Critical | [F] Client role allows IAM escalation, secret reads and deletes on `*`. Trust is Exotica `:root` | OIDC trust per repo and environment, plan/apply roles, permission boundary, resource scoping | M |
| H1 | High | [F] Deploy workflows non-functional: wrong path, no credential source, invalid `secrets` in `if`, health-check job without checkout, Terraform absent | Rewrite after C3 and C6, with Terraform modules | L |
| H2 | High | [F] `terraform apply -auto-approve`, no plan review, undefined state or locking, no migration step or migration rollback | Split plan and apply, protected Environment, per-client backend, migration task and snapshot | L |
| H3 | High | [F] Edits and regeneration don't invalidate approvals. Downstream stages read unapproved artifacts | Content-hash approvals, or PR-based gates with "dismiss stale approvals" | M |
| H4 | High | [F] No orchestration. Approvals trigger nothing. Webhook failures are swallowed | GitHub events and Actions as the orchestrator | M |
| H5 | High | [F] `open_questions` never block. Agents told to guess | Block Gate 1 on high-impact open questions. Feed assumptions into spec and SOW | S–M |
| H6 | High | [F] No retention or deletion policy for client data. [U] client disclosure or DPA for LLM providers | Data-handling statement, lifecycle rules, KMS | M |
| H7 | High | [F] Week 2 code untracked. Branch unpushed. `master` holds only the initial commit | Commit on a branch and push, after C1 and C2 | S |
| M1 | Medium | [F] No schema validation of LLM output. Truncated output saved | Structured outputs and Pydantic. Fail on `max_tokens` | M |
| M2 | Medium | [F] Haiku cost understated 4×. Non-atomic log. Silent mock outputs | Pricing table, atomic append, remove mocks outside tests | S |
| M3 | Medium | [F] Sync client in async handlers. No idempotency | `AsyncAnthropic`, idempotency key or "exists" check | S |
| M4 | Medium | [F] Upload fully read before size check. `.doc` accepted. Unvalidated `project_id` | Streamed cap, magic-byte check, ID regex | S |
| M5 | Medium | [F] No prompt or output evaluation set | Evaluation set of 5–10 past projects with scoring | M |
| M6 | Medium | [F] documents-agent has 0 tests. LLM paths 17–25% covered. Template tests broken. No CI for the ADE repo | Fix templates (UTF-8 `.env`, `aiosqlite`). Add CI running all suites | M |
| M7 | Medium | [F] Templates' tracked `.env` files aren't UTF-8 and break test collection | Re-save as UTF-8. Stop tracking `.env` | S |
| M8 | Medium | [F] DevOps Brain mislabels its source, maps to missing workflows, and picks region by the substring "canada" | Drop it (section 6), or fix and test | S |
| L1 | Low | [F] 5 diverging copies of storage, config and logging code | Shared package, or moot once services are consolidated | S |
| L2 | Low | [J] `ADE-CONTEXT.md` and memory notes claim completion the code doesn't support | Generate status from CI and the issue tracker, not hand-written checklists | S |
| L3 | Low | [F] Runner is bash with `/tmp`; the primary dev machine is Windows | Moot once replaced by GitHub Actions | — |

---

## 5. Phase 3: gap to the goal

### 5.1 Missing per lifecycle stage

| Stage | What exists | Missing for a "factory" |
|---|---|---|
| Requirements | MOM → PRD JSON, Gate 1 | Clarification loop for open questions. Client-facing review. Traceability IDs that survive into code and tests |
| Specification | [J] the PRD *is* the spec today. CLAUDE.md template partly acts as one | A versioned spec document in the project repo: acceptance criteria per story, API contract as OpenAPI, data model, non-functional targets as testable numbers |
| Architecture | Sonnet prompt → CLAUDE.md, infra-spec | Diagram, ADRs, threat model, cost model checked against actuals, alternatives considered |
| Planning | **nothing** | Task breakdown (Spec Kit `tasks`), estimates, milestones, mapping tasks to stories, issues created in GitHub |
| Build | Runner stub | Incremental per-task PRs rather than one giant scaffold PR. Agent guardrails and limits |
| QA | Templates contain pytest. Workflow requires 70% coverage (`python-api.yml:86`) | Acceptance tests generated from the spec's acceptance criteria. Contract tests against OpenAPI. End-to-end tests (Playwright exists only in the scraper template). Test-data strategy. Preview environments |
| Security | GitHub secret scanning and push protection on ([F]) | SAST (CodeQL or Semgrep), dependency audit (`pip-audit`/`npm audit`; Dependabot is **disabled** [F]), container scan (Trivy), IaC scan (Checkov or tfsec), threat model per project, security gate before release |
| Release | Deploy workflow (broken) | Versioning and tags, changelog, staging → production promotion, protected Environments, migration strategy, rollback runbook |
| Operate | Health check only | Logs, metrics and alarms (CloudWatch), uptime check, budget alerts, on-call or runbook, backup and restore tests, handover pack for the client, post-deploy cost-vs-estimate check |

### 5.2 Coupling to Python, FastAPI and AWS

| Place | Coupling | Evidence |
|---|---|---|
| CLAUDE.md template | Hard-codes FastAPI 0.115, SQLAlchemy, Alembic, Loguru, Next 14 | [F] `CLAUDE.md.master-template:35-77` |
| Architecture prompt | Compute rules and modules are AWS-only (Fargate, Lambda, S3+CloudFront) | [F] `architecture-generation-v1…md:34-` |
| Requirements prompt | `compute_recommendation` enumerates AWS services | [F] `requirements-extraction-v1…md:93` |
| Template mapping | 3 separate type→template/workflow maps that must stay in sync | [F] `architecture_service.py:22-35`, `classifier_service.py:14-36`, workflows |
| Workflows | Python test job (`pip`, `pytest`), ECR/ECS | [F] `python-api.yml:71-86` |
| IAM role | AWS CloudFormation only | [F] |
| Agents themselves | Python and FastAPI. Fine as internal tooling, irrelevant to the stack being built | [J] |

**Adding a second stack (for example Node/NestJS or .NET) today requires [J]:**
- A new template directory.
- A new CLAUDE.md variant, because the stack is baked into the single template.
- Edits to 2 prompts.
- Edits to 3 hard-coded maps.
- A new deploy workflow.
- Possibly new Terraform modules.
- Re-validating the evaluation set, which doesn't exist yet.
- Estimate: **1–2 weeks per stack**, mostly spent discovering the implicit assumptions.

**To make stacks pluggable [J]:**
- Define a *stack pack* = template repo + constitution/CLAUDE.md fragment + CI workflow + deploy workflow + allowed Terraform modules.
- Keep one registry file (`stacks.yaml`) that every stage reads.
- Keep architecture prompts stack-neutral; they choose from the registry.
- Then a new stack costs **3–5 days**, most of it the template and the workflow.

### 5.3 Custom services, n8n and Streamlit vs. Claude Code, plugins, GitHub Actions and Spec Kit

[F] Claude Code GitHub Actions (`anthropics/claude-code-action@v1`) runs Claude Code in workflows triggered by events, comments, schedule or dispatch. It supports `prompt`, skills and plugins, `claude_args` (`--max-turns`, `--allowedTools`, `--model`), OIDC/workload-identity auth, and write-access checks on who can trigger it. Source: code.claude.com/docs/en/github-actions.

[F] Spec Kit (MIT) lists Claude Code as an integration (`specify init <project> --integration claude`). It provides constitution, specify, plan, tasks and implement commands, a clarification step, and writes the artifacts into the project repo. Sources: github.com/github/spec-kit and its integrations reference.

| Component | Recommendation | Reason | Effort |
|---|---|---|---|
| meeting-processor (intake: extract and clean) | **KEEP**, harden | [J] Intake of uploads is real, Exotica-specific work no off-the-shelf tool does. Add auth, streamed size cap and retention. Have it write `docs/intake/transcript.md` into the new project repo by opening a PR, instead of private storage | M |
| requirements-agent | **REPLACE** with a Spec Kit `specify` + clarify step run by `claude-code-action`, using your extraction prompt as a skill | [J] The PRD becomes `spec.md` in a PR. Gate 1 becomes a PR review: authenticated, audited, edits invalidate approvals. Keep the prompt and the evaluation set; drop the service | M |
| architecture-agent | **REPLACE** with Spec Kit `plan`, with your compute rules and stack registry in the constitution | [J] Same reasoning. CLAUDE.md and `infra-spec.json` become PR artifacts reviewed at Gate 2 | M |
| (new) planning | **ADOPT** Spec Kit `tasks`, then create GitHub issues from it | [J] Fills the planning gap with no custom code | S |
| claude-code-runner | **REPLACE** with `claude-code-action` on issue or label events, one task per PR | [J] Fixes C5 and gives turn and timeout limits, ephemeral runners and auditable runs | S–M |
| devops-brain | **DROP** | [F] it's a deterministic lookup with no LLM and no scan. [J] Put the deploy target in `infra-spec.json` (reviewed at Gate 2) and select the workflow from it | S |
| documents-agent (SOW/HLR) | **KEEP**, low priority | [J] Commercial documents are Exotica-specific value. Make it read the approved spec from git, remove mocks, add tests. A Claude skill driving `python-docx` in Actions is a later alternative | M |
| n8n | **DROP** (never built) | [J] GitHub events (PR merged, review approved, environment approved, `workflow_dispatch`) already sequence stages durably, with retries and logs. Slack notification is one step. A separate orchestrator adds a server to secure and run | — |
| Streamlit dashboard | **DROP** for now | [J] Use GitHub Projects for pipeline state per project, Anthropic Console usage and cost for LLM spend, and AWS Cost Explorer and Budgets. Revisit with 5+ concurrent projects | — |
| Reusable deploy workflows | **KEEP**, rewrite | [J] Correct idea, wrong execution (H1). Central, SHA-pinned, OIDC, plan/apply split | L |
| Terraform modules | **BUILD** (missing) | [J] Required for any deploy. Start with `ecr-repo`, `ecs-service`, `rds-postgres`, `s3-cloudfront` only | L |
| CloudFormation client role | **KEEP**, rewrite | C6 | M |
| Templates | **KEEP**, fix, and turn into GitHub template repos per stack pack | M7 and M6 | M |
| Prompts | **KEEP** as skills/constitution plus an evaluation set | M5 | M |
| `ade-data/` file store | **REPLACE** with git (specs) plus S3 with lifecycle (raw client input only) | Audit trail comes free with git | S |
| `ADE-CONTEXT.md` | **REPLACE** with `CLAUDE.md` in the repo root, describing the factory itself | Claude Code reads it automatically | S |

---

## 6. Target architecture

```mermaid
flowchart TD
    A[Client MOM / audio upload] -->|authenticated| B[Intake service<br/>meeting-processor, hardened]
    B -->|opens PR: docs/intake/transcript.md| R[(Project repo on GitHub<br/>from stack-pack template)]
    R -->|PR event| S1[Action: claude-code-action<br/>/speckit specify + clarify]
    S1 -->|PR: spec.md + open questions| G1{Gate 1<br/>PR review by CODEOWNER<br/>blocks on open high-impact questions}
    G1 -->|merged| S2[Action: claude-code-action<br/>/speckit plan → CLAUDE.md, infra-spec.json, ADRs]
    S2 --> G2{Gate 2<br/>architecture PR review}
    G2 -->|merged| S3[Action: /speckit tasks → GitHub issues]
    S3 --> S4[Action per issue: claude-code-action<br/>max-turns, allowedTools, sandbox, no cloud creds]
    S4 -->|PR per task| CI[CI: tests, coverage, CodeQL, pip-audit, Trivy, gitleaks, Checkov]
    CI --> G3{Gate 3<br/>code review, required checks}
    G3 -->|merge to main| P[Deploy workflow, SHA-pinned<br/>OIDC → client plan role → terraform plan]
    P --> G4{Gate 4<br/>protected Environment approval of plan}
    G4 --> D[apply role → snapshot → migrate task → ECS deploy → health → rollback]
    D --> O[Operate: CloudWatch alarms, budgets, runbook, Slack notify]
    R -.->|dispatch| DOC[documents-agent: SOW/HLR from approved spec]
```

**Principles [J]:**
- Git is the single source of truth.
- Every gate is a GitHub-native approval with identity, audit, and stale-approval dismissal.
- Agents run only on ephemeral runners with scoped tokens and limits.
- Client AWS is reached only through OIDC with a plan/apply split.
- Custom code exists only where Exotica adds value: intake and commercial documents.

---

## 7. 30/60/90-day plan

### Days 0–30: make it safe and real

1. **Secrets and visibility:** rotate the key (C1), make the repo private (C2), fix `.gitignore`, stop tracking `.env`, add gitleaks pre-commit and CI.
2. **Code on GitHub:** commit the Week 2 code on a feature branch and push (H7). Protect `master` (required review, required checks, dismiss stale approvals).
3. **Workflow ownership:** move workflows to `.github/workflows`, fix the org name, pin SHAs, explicit secrets (C3).
4. **CI for the factory repo:** run all service test suites. Fix the template tests (M6, M7).
5. **Evaluation set:** 5 past projects, a scoring script, and baseline scores for the current extraction prompt (M5).
6. **Prototype in one sandbox repo:** Spec Kit with `claude-code-action` (specify → plan → tasks), with Gate 1 and Gate 2 as PR reviews.

**Exit criteria:**
- Secret scan clean, with no `.env` tracked.
- Repo private. `master` protected.
- CI green on all suites.
- One past project taken from MOM to an approved `spec.md` and `plan.md` in a repo, with gates as PR approvals.
- Evaluation baseline recorded.

### Days 31–60: build and deploy path

1. Rewrite the client role: OIDC trust, plan/apply roles, permission boundary (C6). Test it in one Exotica-owned sandbox account.
2. Terraform: per-account backend and lock, plus `ecr-repo`, `ecs-service`, `rds-postgres`, `s3-cloudfront` (H2).
3. Deploy workflow: plan → protected Environment → apply → migration task with snapshot → deploy → health → rollback (H1, H2).
4. Replace the runner with `claude-code-action`, running per task from issues (C5).
5. Security gates in CI: CodeQL, `pip-audit`/`npm audit`, Trivy, Checkov, Dependabot on.
6. Harden intake: auth, streamed cap, retention lifecycle, ID validation. Write the data-handling statement (C4, H6, M4).

**Exit criteria:**
- An internal FastAPI + Postgres project goes from MOM to running on AWS in the sandbox account. The only human actions are 4 approvals.
- A forced health-check failure rolls back automatically.
- `terraform plan` is visible before approval.
- Measured LLM and Actions cost per project.
- No long-lived AWS keys anywhere.

### Days 61–90: first client and repeatability

1. Run the first real client through the pipeline under the new data-handling statement. Time each stage against the manual baseline.
2. Package the stack-pack registry. Add the Next.js frontend pack.
3. Documents agent: read the approved spec from git, add tests, remove mocks.
4. Operations baseline per project: CloudWatch alarms, budget alert, runbook template, client handover pack.
5. Run the prompt and model evaluation loop on the newer models. Update the cost table.
6. Team handoff: a second person runs a project end to end.

**Exit criteria:**
- One client project live in the client's account.
- Actual monthly cost within ±20% of `infra-spec.json`.
- Two stack packs pass their evaluation projects.
- A teammate completes a run without the CTO touching it.
- Elapsed time and intervention count documented.

---

## 8. Open questions for the owner

1. **Exposed key:** is the key-shaped value in `architecture-agent/.env.production.example` the live production key? I couldn't verify without reading the gitignored overlays. Rotate regardless.
2. **Repository visibility:** is there any reason the repo is public? Should any part (for example the templates) be open-source deliberately?
3. **Approvers:** who approves each gate (names or roles), and must the **client** sign off on the spec or SOW before build starts?
4. **Client data:** are clients told that transcripts go to Anthropic, and audio to OpenAI if Mode 1 is built? Do DPAs exist? What retention period will you commit to in the SOW?
5. **Repository ownership:** are project repos created in Exotica's GitHub org and transferred at handoff, or created in the client's org from day one? This determines where OIDC trust and the workflows live.
6. **Cloud scope:** is AWS the only deploy target for the next 12 months? Which second stack matters most commercially (Node, .NET, mobile)?
7. **Budgets:** what is the acceptable LLM plus CI spend per project, and the hard cap per agent run?
8. **Other runs:** were pipeline runs done in `/tmp/ade-data` or elsewhere outside `05-agents/ade-data/`? There's no architecture-stage output in the repo copy.
9. **Spec Kit adoption:** are you willing to adopt Spec Kit's artifact layout (constitution, spec, plan, tasks) as the Exotica standard, or must the current PRD JSON schema be preserved for the SOW and HLR generators?
10. **Timeline:** given the 9-month slip, what is the real deadline, and is a first client already waiting on this?

---

*Sources consulted:*
- [Claude Code GitHub Actions](https://code.claude.com/docs/en/github-actions)
- [Claude Code sandboxing](https://code.claude.com/docs/en/sandboxing)
- [GitHub: reusing workflows](https://docs.github.com/en/actions/sharing-automations/reusing-workflows)
- [GitHub: contexts](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts)
- [GitHub Spec Kit](https://github.com/github/spec-kit)
- [Spec Kit integrations](https://github.github.com/spec-kit/reference/integrations.html)
- Anthropic model pricing table (claude-api reference, cached 2026-11-03)
