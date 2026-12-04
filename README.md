# Exotica Autonomous Delivery Engine (ADE)

**Exotica IT Solutions | Rohitash Sharma, CTO | Internal use only**

An internal platform that takes a client discovery call and produces a running, deployed product on AWS — with only 3 human approval gates.

> Discovery call Monday → deployed prototype Friday. Zero repeated setup work.

---

## How It Works

```
MOM / Audio / Live Recording
        |
        v
Meeting Processor  →  clean transcript  →  S3
        |
        v  [GATE 1: PRD review — 2 min]
Requirements Agent  →  structured PRD JSON  →  S3
        |
        +──────────────────────────────────────────+
        v                                          v
Documents Agent  →  SOW.docx + HLR.docx       Architecture Agent  →  CLAUDE.md + infra-spec.json
  [GATE: SOW + HLR approval — 5 min]            [GATE 2: Architecture review — 10 min]
        +──────────────────────────────────────────+
        |
        v
Claude Code Runner  →  git clone → claude --dangerously-skip-permissions → PR
        |
        v  [GATE 3: Engineer reviews PR — 15 min]
DevOps Brain  →  DeploymentDecision (compute type, workflow, Terraform modules)
GitHub Actions  →  test → build → ECR push → Terraform → ECS deploy → health check
        |
        v
LIVE ON AWS  →  Slack: "Project X deployed to https://..."
```

---

## Current Status — Documents Agent Added

| Component | Status | Path |
|-----------|--------|------|
| Repo structure | Done | — |
| AWS cross-account role | Done | `07-aws-setup/` |
| python-fastapi template | Done | `02-templates/python-fastapi/` |
| nextjs-frontend template | Done | `02-templates/nextjs-frontend/` |
| scraper-pipeline template | Done | `02-templates/scraper-pipeline/` |
| Requirements extraction prompt | Done | `01-prompts/` |
| Architecture generation prompt | Done | `01-prompts/` |
| SOW generation prompt | Done | `01-prompts/sow-generation-v1-*.md` |
| HLR generation prompt | Done | `01-prompts/hlr-generation-v1-*.md` |
| Master CLAUDE.md template | Done | `03-claude-md/` |
| Meeting Processor (Mode 2) | Done | `05-agents/meeting-processor/` |
| Requirements Agent + Gate 1 | Done | `05-agents/requirements-agent/` |
| Architecture Agent + Gate 2 | Done | `05-agents/architecture-agent/` |
| DevOps Brain | Done | `05-agents/devops-brain/` |
| Documents Agent (SOW + HLR) | Done | `05-agents/documents-agent/` |
| Claude Code Runner | Done | `05-agents/claude-code-runner/` |
| GitHub Actions workflows | Done | `04-devops/github-workflows/` |
| E2E test script (full pipeline) | Done | `05-agents/test_e2e.py` |
| Terraform modules | Week 3 | `04-devops/terraform-modules/` |
| N8N orchestrator | Week 4 | `06-orchestrator/` |
| Internal dashboard | Week 4 | `05-agents/internal-dashboard/` |

---

## Repository Structure

```
exotica-delivery-engine/
├── .env.local                           ← ROOT shared secrets (ONE file to fill — gitignored)
├── .env.local.example                   ← Template — copy and fill in
├── 01-prompts/                          Claude prompts (versioned)
│   ├── requirements-extraction-v1.md    Claude Haiku — extracts PRD from transcript
│   └── architecture-generation-v1.md    Claude Sonnet — generates CLAUDE.md + infra-spec
├── 02-templates/                        Scaffold templates for new client projects
│   ├── python-fastapi/                  FastAPI + SQLAlchemy + Alembic + Loguru
│   ├── nextjs-frontend/                 Next.js 14 + TypeScript + Tailwind
│   └── scraper-pipeline/               Playwright + DB writer + Alembic
├── 03-claude-md/
│   └── CLAUDE.md.master-template        Architecture Agent fills this per project
├── 04-devops/
│   ├── github-workflows/               Reusable GitHub Actions (python-api, scraper, frontend)
│   └── terraform-modules/              IaC modules (Week 3)
├── 05-agents/                           ADE microservices
│   ├── meeting-processor/               Port 8001 — accepts MOM/transcript, cleans via Claude
│   ├── requirements-agent/              Port 8002 — extracts PRD, Gate 1 approval
│   ├── architecture-agent/              Port 8003 — generates CLAUDE.md + infra-spec, Gate 2
│   ├── devops-brain/                    Port 8004 — reads infra-spec, returns DeploymentDecision
│   ├── documents-agent/                 Port 8005 — generates SOW.docx + HLR.docx, approval gates
│   │   └── templates/                   Placeholder .docx templates (replace with real ones)
│   ├── claude-code-runner/              run.sh — clones repo, runs Claude Code, opens PR
│   ├── ade-data/                        Local shared volume (gitignored project files)
│   └── test_e2e.py                      End-to-end validation (full pipeline)
├── 06-orchestrator/                     N8N workflow exports (Week 4)
├── 07-aws-setup/
│   ├── client-deploy-role.json          CloudFormation — send to every new client
│   └── setup-instructions.md           Client onboarding guide
├── ADE-CONTEXT.md                       Master context — paste into any Claude session
├── docker-compose.dev.yml               Starts all 5 services together
└── Makefile                             make local / make test / make down
```

---

## Quick Start

### Step 1 — Create your env file (once, at repo root)

```bash
cp .env.local.example .env.local
```

Open `.env.local` and set your API key:

```bash
ANTHROPIC_API_KEY=sk-ant-...   # get from console.anthropic.com → API Keys
```

That's it. All 5 services share this one file — you never touch per-service env files for the API key.

### Step 2 — Start all services

```bash
make local
```

This builds all 5 Docker images and starts them. First run takes ~2 min (downloading base images).

```
LOCAL mode  (.env + .env.local)
  meeting-processor    http://localhost:8001/health
  requirements-agent   http://localhost:8002/health
  architecture-agent   http://localhost:8003/health
  devops-brain         http://localhost:8004/health
  documents-agent      http://localhost:8005/health
```

### Step 3 — Run the end-to-end test

```bash
make test
# or on Windows (handles Unicode):
PYTHONUTF8=1 python 05-agents/test_e2e.py
```

This runs the complete Week 1+2 pipeline with a sample MOM and verifies every service.

### Other commands

```bash
make logs           # tail logs from all 4 services (Ctrl+C to exit)
make down           # stop everything
make restart        # restart without rebuilding (picks up .env changes)
make clean          # stop + wipe /tmp/ade-data
make help           # show all targets
```

---

## Environment Variables

### How env files load (per service)

Each service's `docker-compose.yml` loads in this order (last wins):

```
.env                   ← service base defaults (committed, no secrets)
../../.env.local       ← ROOT shared secrets    (you fill this once)
.env.local             ← service-specific only  (webhook URLs, etc.)
```

### Root `.env.local` — shared across all services

| Variable | Required | Where to get |
|----------|----------|--------------|
| `ANTHROPIC_API_KEY` | Yes (for real Claude output) | console.anthropic.com → API Keys |
| `LOCAL_STORAGE_PATH` | Dev only | `/tmp/ade-data` (already set in example) |
| `DEBUG` | No | `true` (already set in example) |
| `ENVIRONMENT` | No | `local` (already set in example) |

### Per-service `.env.local` — service-specific only

These files only need webhook URLs. The API key comes from the root file.

| File | Variable | Notes |
|------|----------|-------|
| `05-agents/meeting-processor/.env.local` | `GATE1_WEBHOOK_URL` | Leave blank locally |
| | `OPENAI_API_KEY` | Only for Mode 1 audio (Week 3) |
| `05-agents/requirements-agent/.env.local` | `GATE1_WEBHOOK_URL` | Leave blank locally |
| | `REQUIREMENTS_PROMPT_PATH` | Auto-finds if blank |
| `05-agents/architecture-agent/.env.local` | `GATE2_WEBHOOK_URL` | Leave blank locally |
| `05-agents/devops-brain/.env.local` | *(nothing — file exists but is empty)* | — |
| `05-agents/documents-agent/.env.local` | `GATE_SOW_WEBHOOK_URL` | Leave blank locally |
| | `GATE_HLR_WEBHOOK_URL` | Leave blank locally |

### For production testing (real S3)

```bash
# Fill in once — same single-file pattern
cp .env.production.example .env.production   # (create this when ready for prod)
make prod-test
```

| Command | Loads | Storage | Debug |
|---------|-------|---------|-------|
| `make local` | `.env` + `.env.local` | `/tmp/ade-data` (no AWS) | on |
| `make prod-test` | `.env` + `.env.production` | real S3 | off |

---

## Testing Guide

### Level 1 — Unit Tests (no Docker, no API keys)

```bash
cd 05-agents/meeting-processor  && pip install -r requirements.txt && pytest -v
cd 05-agents/requirements-agent && pip install -r requirements.txt && pytest -v
cd 05-agents/architecture-agent && pip install -r requirements.txt && pytest -v
cd 05-agents/devops-brain       && pip install -r requirements.txt && pytest -v
cd 05-agents/documents-agent    && pip install -r requirements.txt && pytest -v
```

All use mocks — no real Claude calls, no AWS.

---

### Level 2 — Health Checks (Docker, no API key needed)

Services start and return healthy even without a real API key (mock mode).

```bash
make local

curl http://localhost:8001/health   # → {"status":"healthy","storage_mode":"local"}
curl http://localhost:8002/health   # → {"status":"healthy","storage_mode":"local"}
curl http://localhost:8003/health   # → {"status":"healthy","storage_mode":"local"}
curl http://localhost:8004/health   # → {"status":"healthy","storage_mode":"local"}
curl http://localhost:8005/health   # → {"status":"healthy","storage_mode":"local"}

make down
```

---

### Level 3 — Manual API Test (requires ANTHROPIC_API_KEY in `.env.local`)

```bash
make local

# Every call except /health needs your ADE token (its hash is in ADE_API_TOKENS,
# see .env.local.example). Approvals are recorded in the token owner's name.
export ADE_API_TOKEN=<your token>
AUTH="Authorization: Bearer $ADE_API_TOKEN"

# Approve exactly the version you reviewed: the services return content_sha256
# with each GET and refuse an approval for any other version (409).
approve() {  # approve <GET url> <approve url> [notes]
  local hash
  hash=$(curl -s -H "$AUTH" "$1" | python -c "import json,sys;print(json.load(sys.stdin)['content_sha256'])")
  curl -X POST "$2" -H "$AUTH" -H "Content-Type: application/json" \
    -d "{\"content_sha256\": \"$hash\", \"notes\": \"${3:-}\"}"
}

# Step 1: Submit a MOM document
curl -X POST http://localhost:8001/process-meeting -H "$AUTH" \
  -F "transcript_text=Meeting March 1 2026. Client: Acme Logistics. Need driver portal, admin dashboard. 50 drivers, 200 orders/day. AWS ca-central-1."

# → { "project_id": "2026-03-01-a1b2c3d4", "clean_transcript": "...", ... }
export PROJECT_ID=2026-03-01-a1b2c3d4

# Step 2: Extract PRD, then review it (note unresolved_open_questions)
curl -X POST -H "$AUTH" http://localhost:8002/extract-requirements/$PROJECT_ID
curl -H "$AUTH" http://localhost:8002/requirements/$PROJECT_ID

# Step 3: Resolve every open question: answer it, or accept its stated assumption
# (or -d '{"accept_assumption": true}')
curl -X POST -H "$AUTH" -H "Content-Type: application/json" \
  http://localhost:8002/requirements/$PROJECT_ID/open-questions/OQ-001 \
  -d '{"answer": "Only admins can cancel orders"}'

# Step 4: Gate 1 — approve the PRD you reviewed
approve http://localhost:8002/requirements/$PROJECT_ID \
        http://localhost:8002/requirements/$PROJECT_ID/approve "Looks good"

# Step 5: Generate architecture (Claude Sonnet — takes 30-90s), then review it
curl -X POST -H "$AUTH" http://localhost:8003/generate-architecture/$PROJECT_ID
curl -H "$AUTH" http://localhost:8003/architecture/$PROJECT_ID

# Step 6: Gate 2 — approve the CLAUDE.md, infra-spec and blueprint you reviewed
approve http://localhost:8003/architecture/$PROJECT_ID \
        http://localhost:8003/architecture/$PROJECT_ID/approve

# Step 7: Get deployment decision
curl -X POST -H "$AUTH" http://localhost:8004/deployment-decision/$PROJECT_ID

# Step 8: Generate, review and approve the SOW, then the HLR
curl -X POST -H "$AUTH" http://localhost:8005/generate-sow/$PROJECT_ID
approve http://localhost:8005/sow/$PROJECT_ID http://localhost:8005/sow/$PROJECT_ID/approve
curl -X POST -H "$AUTH" http://localhost:8005/generate-hlr/$PROJECT_ID
approve http://localhost:8005/hlr/$PROJECT_ID http://localhost:8005/hlr/$PROJECT_ID/approve

# Step 11: Run Claude Code (after Gate 2 — needs gh CLI + GitHub token)
python 05-agents/claude-code-runner/run.py $PROJECT_ID
```

---

### Level 4 — Full End-to-End Test (automated)

Runs the entire pipeline automatically with a sample MOM.

```bash
# Prerequisites: all 5 services running (make local), ANTHROPIC_API_KEY set
pip install httpx

# Full pipeline (all steps)
PYTHONUTF8=1 python 05-agents/test_e2e.py

# Week 1 only (stops after Gate 1)
PYTHONUTF8=1 python 05-agents/test_e2e.py --week1-only

# Week 2 + documents (on an existing Gate 1-approved project)
PYTHONUTF8=1 python 05-agents/test_e2e.py --project-id 2026-03-01-a1b2c3d4

# Documents only (SOW + HLR on an existing Gate 1-approved project)
PYTHONUTF8=1 python 05-agents/test_e2e.py --project-id 2026-03-01-a1b2c3d4 --documents-only

# Skip documents (Week 1 + 2 only)
PYTHONUTF8=1 python 05-agents/test_e2e.py --skip-documents
```

Expected output:

```
WEEK 1: MOM -> Transcript -> PRD -> Gate 1
STEP 0: Checking Week 1 services...
  OK meeting-processor (port 8001) is healthy
  OK requirements-agent (port 8002) is healthy
STEP 1: Processing MOM document...
  OK project_id: 2026-03-01-a1b2c3d4
STEP 2: Extracting requirements (Claude Haiku)...
  OK project_type: fullstack (high confidence)
  OK LLM cost: $0.0148
STEP 4: Gate 1 -- Approving PRD...
  OK Approved by: Rohitash
WEEK 1 COMPLETE

WEEK 2: Architecture Generation -> Gate 2 -> Deployment Decision
STEP 5 (pre): Checking Week 2 services...
  OK architecture-agent (port 8003) is healthy
  OK devops-brain (port 8004) is healthy
STEP 5: Generating architecture (Claude Sonnet)...
  OK infra_spec.compute_type: fargate-service
  OK LLM cost: $0.0420
STEP 7: Gate 2 -- Approving architecture...
  OK Approved by: Rohitash
STEP 8: Getting deployment decision (devops-brain)...
  OK github_workflow: python-api.yml
  OK terraform_modules: ["ecr-repo", "ecs-service", "rds-postgres"]
WEEK 2 COMPLETE

ALL STEPS PASSED
```

**Files created in `05-agents/ade-data/{project_id}/`:**

```
original-input.txt                 ← raw MOM text
transcript.md                      ← Claude-cleaned structured MOM
metadata.json
requirements.json                  ← PRD (Claude Haiku)
requirements-approved.json         ← Gate 1 approval record
architecture/CLAUDE.md             ← Claude Code instruction file
architecture/infra-spec.json       ← machine-readable infra spec
architecture/blueprint.md          ← human-readable summary
architecture/architecture-approved.json  ← Gate 2 approval record
devops/deployment-decision.json    ← DeploymentDecision (compute type, workflow, etc.)
documents/sow.docx                 ← Statement of Work (Word doc)
documents/sow-content.json         ← SOW structured content (Claude's output)
documents/sow-approved.json        ← SOW approval record
documents/hlr.docx                 ← High Level Response (Word doc)
documents/hlr-content.json         ← HLR structured content
documents/hlr-approved.json        ← HLR approval record
llm-calls.jsonl                    ← all Claude call logs (tokens, cost, latency)
```

---

### Level 5 — AWS Integration Test (real S3)

```bash
# Create the shared S3 bucket once
aws s3 mb s3://exotica-ade-data --region ca-central-1

# Fill in .env.production (leave LOCAL_STORAGE_PATH absent → uses real S3)
# Start in prod-test mode
make prod-test
PYTHONUTF8=1 python 05-agents/test_e2e.py

# Verify files went to S3
aws s3 ls s3://exotica-ade-data/ --recursive
```

---

## External Integrations

### 1. Anthropic (Claude API) — Required for real output

**Set once** in the root `.env.local`:
```
ANTHROPIC_API_KEY=sk-ant-...
```

All 4 services pick it up automatically.

**Without this key:** Services run in mock mode — transcript won't be cleaned by Claude, PRD will be mocked, architecture won't be generated. Health checks and service startup still work.

**Models used:**
- `claude-haiku-4-5-20251001` — transcript cleaning + PRD extraction + SOW + HLR (~$0.01/project)
- `claude-sonnet-4-6` — architecture generation (~$0.04/project)

---

### 2. AWS — Required for production, optional for local dev

**Local dev:** `LOCAL_STORAGE_PATH=/tmp/ade-data` (set in root `.env.local`). No AWS credentials needed.

**Production:** Unset `LOCAL_STORAGE_PATH` → services use S3 bucket `exotica-ade-data`.

**Cross-account deploy role:** For each new client, send them `07-aws-setup/client-deploy-role.json` + `07-aws-setup/setup-instructions.md`. They create the `ExoticaDeployRole` in their AWS account. GitHub Actions assumes it via:
```
role-to-assume: arn:aws:iam::{CLIENT_ACCOUNT_ID}:role/ExoticaDeployRole
external-id: exotica-{CLIENT_NAME}
```

---

### 3. GitHub (for Claude Code Runner)

Used by `05-agents/claude-code-runner/run.sh` to clone repos and open PRs.

```bash
gh auth login   # or set GITHUB_TOKEN in the environment
```

---

### 4. OpenAI Whisper — Week 3 (audio upload)

Set `OPENAI_API_KEY` in `05-agents/meeting-processor/.env.local` when Mode 1 (audio upload) is implemented.

---

### 5. N8N webhooks — Week 4

Webhook URLs go in per-service `.env.local` files (not the root one):
- `GATE1_WEBHOOK_URL` → requirements-agent + meeting-processor
- `GATE2_WEBHOOK_URL` → architecture-agent
- `GATE_SOW_WEBHOOK_URL` → documents-agent
- `GATE_HLR_WEBHOOK_URL` → documents-agent

Leave blank until N8N is deployed on Exotica internal AWS.

---

### 6. Slack — GitHub Actions notifications

Set `SLACK_WEBHOOK_URL` as a **GitHub repo secret** (not in `.env` files) on each client project.

---

## Week 3 — What's Coming

- **Real SOW/HLR templates** — replace `05-agents/documents-agent/templates/*.docx` with branded Exotica templates
- **Terraform modules** — ECR, ECS service, RDS, CloudFront, S3 static hosting
- **Mode 1** — audio file upload (mp3/mp4/wav) via OpenAI Whisper in meeting-processor
- **GitHub Actions: `scraper-task.yml`** — scheduled ECS task deploy pipeline (stub exists)
- **GitHub Actions: `frontend-static.yml`** — S3/CloudFront deploy pipeline (stub exists)

---

*Exotica IT Solutions | London, Ontario, Canada | ADE v2 | Internal confidential*
