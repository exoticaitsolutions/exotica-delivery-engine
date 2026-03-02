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
        v  [GATE 2: Architecture review — 10 min]
Architecture Agent  →  CLAUDE.md + GitHub repo  →  Claude Code Runner  →  PR
        |
        v  [GATE 3: Engineer reviews PR — 15 min]
DevOps Brain  →  DeploymentDecision
GitHub Actions  →  test → build → ECR push → Terraform → ECS deploy → health check
        |
        v
LIVE ON AWS  →  Slack: "Project X deployed to https://..."
```

---

## Current Status — Week 1 Complete

| Component | Status | Path |
|-----------|--------|------|
| Repo structure | Done | — |
| AWS cross-account role | Done | `07-aws-setup/` |
| python-fastapi template | Done | `02-templates/python-fastapi/` |
| nextjs-frontend template | Done | `02-templates/nextjs-frontend/` |
| scraper-pipeline template | Done | `02-templates/scraper-pipeline/` |
| Requirements extraction prompt | Done | `01-prompts/` |
| Architecture generation prompt | Done | `01-prompts/` |
| Master CLAUDE.md template | Done | `03-claude-md/` |
| Meeting Processor (Mode 2) | Done | `05-agents/meeting-processor/` |
| Requirements Agent + Gate 1 | Done | `05-agents/requirements-agent/` |
| E2E test script | Done | `05-agents/test_e2e.py` |
| Architecture Agent | Week 2 | `05-agents/architecture-agent/` |
| Claude Code Runner | Week 2 | `05-agents/claude-code-runner/` |
| DevOps Brain | Week 2 | `05-agents/devops-brain/` |
| GitHub Actions workflows | Week 2 | `04-devops/github-workflows/` |
| Terraform modules | Week 3 | `04-devops/terraform-modules/` |
| N8N orchestrator | Week 4 | `06-orchestrator/` |
| Internal dashboard | Week 4 | `05-agents/internal-dashboard/` |

---

## Repository Structure

```
exotica-delivery-engine/
├── 01-prompts/                          Claude prompts (versioned)
│   ├── requirements-extraction-v1-DATE.md   Claude Haiku — extracts PRD from transcript
│   └── architecture-generation-v1-DATE.md   Claude Sonnet — generates CLAUDE.md + infra-spec
├── 02-templates/                        Scaffold templates for new client projects
│   ├── python-fastapi/                  FastAPI + SQLAlchemy + Alembic + Loguru
│   ├── nextjs-frontend/                 Next.js 14 + TypeScript + Tailwind
│   └── scraper-pipeline/               Playwright + DB writer + Alembic
├── 03-claude-md/
│   └── CLAUDE.md.master-template        Architecture Agent fills this per project
├── 04-devops/
│   ├── github-workflows/               Reusable GitHub Actions (Week 2)
│   └── terraform-modules/              IaC modules (Week 3)
├── 05-agents/                           ADE microservices
│   ├── meeting-processor/               Port 8001 — accepts MOM/transcript, cleans via Claude
│   ├── requirements-agent/              Port 8002 — extracts PRD, Gate 1 approval
│   ├── architecture-agent/              Port 8003 (Week 2)
│   ├── devops-brain/                    Port 8004 (Week 2)
│   ├── claude-code-runner/              Bash script (Week 2)
│   └── test_e2e.py                      End-to-end validation script
├── 06-orchestrator/                     N8N workflow exports (Week 4)
├── 07-aws-setup/
│   ├── client-deploy-role.json          CloudFormation — send to every new client
│   └── setup-instructions.md           Client onboarding guide
├── ADE-CONTEXT.md                       Master context — paste into any Claude session
└── README.md                           This file
```

---

## External Integrations

All integrations and where to configure them:

### 1. Anthropic (Claude API) — REQUIRED NOW

Used by: meeting-processor (transcript cleaning), requirements-agent (PRD extraction)

**Where to set:**
```
05-agents/meeting-processor/.env    →  ANTHROPIC_API_KEY=sk-ant-...
05-agents/requirements-agent/.env   →  ANTHROPIC_API_KEY=sk-ant-...
```

**Get your key:** https://console.anthropic.com → API Keys

**Without this key:** Both services fall back gracefully — meeting-processor returns the raw text unformatted, requirements-agent returns a mock PRD. The e2e test still passes. Set the key when you want real Claude output.

**Models used:**
- `claude-haiku-4-5-20251001` — transcript cleaning + PRD extraction (cheap, fast)
- `claude-sonnet-4-6` — architecture generation (Week 2, more expensive)

**Cost estimate per project run:** ~$0.01–0.03 (Haiku is very cheap at $0.25/1M input tokens)

---

### 2. AWS — REQUIRED for Production, Optional for Local Dev

Used by: meeting-processor and requirements-agent (S3 storage), GitHub Actions (cross-account deploy)

#### 2a. S3 Storage (both services)

**Local dev — no AWS needed:** Set `LOCAL_STORAGE_PATH=/tmp/ade-data` in both `.env` files. All files go to your local filesystem. This is the default in docker-compose.yml.

**Production:** Remove `LOCAL_STORAGE_PATH` from env. Services use `boto3` with your AWS credentials.

```
05-agents/meeting-processor/.env    →  S3_BUCKET=exotica-ade-data
                                        AWS_REGION=ca-central-1
                                        LOCAL_STORAGE_PATH=   (blank = use real S3)
05-agents/requirements-agent/.env   →  S3_BUCKET=exotica-ade-data
                                        AWS_REGION=ca-central-1
                                        LOCAL_STORAGE_PATH=
```

**AWS credentials for S3:** Configure via `aws configure` or set environment variables:
```
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=ca-central-1
```
The IAM user/role needs: `s3:PutObject`, `s3:GetObject`, `s3:ListBucket` on `exotica-ade-data`.

Create the S3 bucket once:
```bash
aws s3 mb s3://exotica-ade-data --region ca-central-1
```

#### 2b. Cross-Account Deploy Role (for client deploys)

**For each new client:** Send them `07-aws-setup/client-deploy-role.json` + `07-aws-setup/setup-instructions.md`.
They create the role in their AWS account. You get back their Role ARN.

**In GitHub Actions (Week 2):** Set these repo variables per client project:
```
CLIENT_AWS_ACCOUNT_ID   = 123456789012
CLIENT_NAME             = acme          (matches ExternalId: exotica-acme)
AWS_REGION              = ca-central-1
APP_NAME                = acme-portal
ENVIRONMENT             = production
```

**Test role assumption manually:**
```bash
aws sts assume-role \
  --role-arn arn:aws:iam::CLIENT_ACCOUNT_ID:role/ExoticaDeployRole \
  --role-session-name ExoticaTest \
  --external-id exotica-CLIENT_NAME
```

---

### 3. OpenAI (Whisper) — REQUIRED for Mode 1 Audio Upload (Week 2)

Used by: meeting-processor (audio file transcription — mp3, mp4, wav)

**Where to set:**
```
05-agents/meeting-processor/.env    →  OPENAI_API_KEY=sk-...
                                        WHISPER_MODE=api       (default: uses OpenAI API)
                                     or WHISPER_MODE=local     (self-hosted faster-whisper, HIPAA clients)
```

**Get your key:** https://platform.openai.com/api-keys

**Not needed for Week 1** — Mode 2 (MOM upload) has no audio dependency.

---

### 4. GitHub (gh CLI + token) — REQUIRED for Architecture Agent (Week 2)

Used by: architecture-agent (creates client project repos), claude-code-runner (clones repo, opens PR)

**Where to set:**
```
05-agents/architecture-agent/.env   →  GITHUB_TOKEN=ghp_...
                                        GITHUB_ORG=exotica-it
05-agents/claude-code-runner/.env   →  GITHUB_TOKEN=ghp_...
```

**Get a token:** GitHub → Settings → Developer settings → Personal access tokens → Classic
Scopes needed: `repo`, `workflow`, `admin:org` (to create org repos)

**Or use gh CLI:**
```bash
gh auth login
```

---

### 5. N8N Webhook (Gate 1 → Gate 2 trigger) — OPTIONAL until Week 4

Used by: requirements-agent (fires webhook when Gate 1 is approved)

**Where to set:**
```
05-agents/requirements-agent/.env   →  GATE1_WEBHOOK_URL=https://your-n8n.example.com/webhook/gate1
```

**Without this:** Gate 1 approval works fine — it just doesn't auto-trigger the next step. You trigger the architecture agent manually (or via curl) in the meantime.

**Week 4:** N8N deployed on Exotica internal AWS. All 5 webhooks wired automatically.

---

### 6. Slack — OPTIONAL until Week 2

Used by: GitHub Actions (deploy notifications — Week 2+)

**Where to set:** In GitHub repo secrets (not in `.env` files):
```
SLACK_WEBHOOK_URL   →  https://hooks.slack.com/services/...
```

**Get a webhook:** Slack → Your Workspace → Apps → Incoming Webhooks

---

## Testing Guide

### Level 1 — Unit Tests (no external services needed)

All tests use mocks. No API keys, no Docker, no AWS required.

```bash
# Meeting Processor
cd 05-agents/meeting-processor
pip install -r requirements.txt
pytest --cov=app tests/ -v

# Requirements Agent
cd 05-agents/requirements-agent
pip install -r requirements.txt
pytest --cov=app tests/ -v

# Scaffold templates
cd 02-templates/python-fastapi
pip install -r requirements-dev.txt aiosqlite
pytest --cov=app tests/ -v

cd 02-templates/scraper-pipeline
pip install -r requirements.txt
pytest tests/ -v
```

Expected: all tests pass. No external calls made.

---

### Level 2 — Docker Compose (no API keys needed)

Tests that services start, connect to their dependencies, and return healthy.

```bash
# Python FastAPI template
cd 02-templates/python-fastapi
docker-compose up
# Expect: api + db both healthy. Visit http://localhost:8000/health → {"status":"healthy"}

# Next.js template
cd 02-templates/nextjs-frontend
docker-compose up
# Expect: web starts on port 3000. Visit http://localhost:3000

# Scraper template
cd 02-templates/scraper-pipeline
docker-compose up
# Expect: db starts healthy, scraper connects, runs, exits 0

# Meeting Processor (no API key — returns raw text, still works)
cd 05-agents/meeting-processor
cp .env.example .env
docker-compose up
curl http://localhost:8001/health
# → {"status":"healthy","storage_mode":"local"}

# Requirements Agent
cd 05-agents/requirements-agent
cp .env.example .env
docker-compose up
curl http://localhost:8002/health
# → {"status":"healthy","storage_mode":"local"}
```

---

### Level 3 — Live Claude API Test (requires ANTHROPIC_API_KEY)

Tests the actual Claude Haiku integration for transcript cleaning and PRD extraction.

```bash
# 1. Set your API key in both .env files
echo "ANTHROPIC_API_KEY=sk-ant-YOUR_KEY" >> 05-agents/meeting-processor/.env
echo "ANTHROPIC_API_KEY=sk-ant-YOUR_KEY" >> 05-agents/requirements-agent/.env

# 2. Start both services
cd 05-agents/meeting-processor && docker-compose up -d
cd ../requirements-agent && docker-compose up -d

# 3. Test meeting processor — paste text
curl -X POST http://localhost:8001/process-meeting \
  -F "transcript_text=Meeting on March 1 2026. Attendees: Rohit, Alice Chen (client). We discussed building a delivery tracking portal. Client needs drivers to update delivery status from mobile. Admin dashboard to view all orders. 50 drivers, 200 orders/day. AWS ca-central-1 only."

# Response: { "project_id": "2026-03-01-XXXXXXXX", "clean_transcript": "## Meeting Details...", ... }
# Save the project_id

# 4. Test with a real file
curl -X POST http://localhost:8001/process-meeting \
  -F "mom_file=@/path/to/your-meeting-notes.pdf"

# 5. Extract requirements
curl -X POST http://localhost:8002/extract-requirements/YOUR_PROJECT_ID
# → { "requirements": { "project_type": "fullstack", "user_stories": [...], ... } }

# 6. Approve Gate 1
curl -X POST http://localhost:8002/requirements/YOUR_PROJECT_ID/approve \
  -H "Content-Type: application/json" \
  -d '{"approved_by": "Rohitash", "notes": "Looks good"}'
```

---

### Level 4 — Full End-to-End Test

Runs the complete Week 1 pipeline automatically with a sample MOM.

```bash
# Prerequisites: both services running (Level 3 setup above)
pip install httpx
python 05-agents/test_e2e.py
```

Expected output:
```
STEP 0: Checking services...
  ✓ meeting-processor (port 8001) is healthy
  ✓ requirements-agent (port 8002) is healthy
STEP 1: Processing MOM document...
  ✓ project_id: 2026-03-01-a1b2c3d4
STEP 2: Extracting requirements (Claude Haiku)...
  ✓ project_type: fullstack (high confidence)
  ✓ LLM cost: $0.0148
STEP 3: Retrieving PRD...
  ✓ PRD retrieved, approved=False
STEP 4: Gate 1 — Approving PRD...
  ✓ Approved by: Rohitash
STEP 5: Verifying Gate 1 state...
  ✓ requirements.approved = True
ALL STEPS PASSED — Week 1 Pipeline Validated
```

**Files created in `/tmp/ade-data/{project_id}/` after a successful run:**
```
original-input.txt        ← raw input
transcript.md             ← Claude-cleaned structured MOM
metadata.json             ← project_id, word_count, timestamps
requirements.json         ← full PRD JSON from Claude Haiku
requirements-approved.json ← Gate 1 approval record
llm-calls.jsonl           ← token counts, costs, latencies
```

---

### Level 5 — AWS Integration Test (requires AWS credentials)

Tests real S3 storage instead of local filesystem.

```bash
# 1. Create S3 bucket (one-time)
aws s3 mb s3://exotica-ade-data --region ca-central-1

# 2. Update .env — remove LOCAL_STORAGE_PATH
sed -i 's/LOCAL_STORAGE_PATH=.*/LOCAL_STORAGE_PATH=/' 05-agents/meeting-processor/.env
sed -i 's/LOCAL_STORAGE_PATH=.*/LOCAL_STORAGE_PATH=/' 05-agents/requirements-agent/.env

# 3. Restart services and run e2e test
docker-compose restart
python 05-agents/test_e2e.py

# 4. Verify files in S3
aws s3 ls s3://exotica-ade-data/ --recursive
```

---

### Level 6 — AWS Cross-Account Role Test

Verifies the client CloudFormation template works.

```bash
# 1. Deploy the CloudFormation stack in a test AWS account
aws cloudformation deploy \
  --template-file 07-aws-setup/client-deploy-role.json \
  --stack-name ExoticaDeployRole-Test \
  --parameter-overrides \
    ExoticaAWSAccountId=YOUR_EXOTICA_ACCOUNT_ID \
    ClientName=testclient \
    AWSRegion=ca-central-1 \
  --capabilities CAPABILITY_NAMED_IAM \
  --region ca-central-1

# 2. Get the role ARN from outputs
aws cloudformation describe-stacks \
  --stack-name ExoticaDeployRole-Test \
  --query "Stacks[0].Outputs[?OutputKey=='RoleARN'].OutputValue" \
  --output text

# 3. Test role assumption from Exotica account
aws sts assume-role \
  --role-arn arn:aws:iam::TEST_ACCOUNT_ID:role/ExoticaDeployRole \
  --role-session-name ExoticaTest \
  --external-id exotica-testclient

# Success = JSON with AssumedRoleUser + Credentials
```

---

## Environment Variables — Complete Reference

### meeting-processor (`05-agents/meeting-processor/.env`)

| Variable | Required | Default | Where to get |
|----------|----------|---------|--------------|
| `ANTHROPIC_API_KEY` | For real Claude output | *(empty = mock mode)* | console.anthropic.com |
| `CLAUDE_CLEANING_MODEL` | No | `claude-haiku-4-5-20251001` | — |
| `LOCAL_STORAGE_PATH` | Dev only | `/tmp/ade-data` | Any local path |
| `S3_BUCKET` | Prod only | `exotica-ade-data` | Create in AWS S3 |
| `AWS_REGION` | Prod only | `ca-central-1` | Your AWS region |
| `OPENAI_API_KEY` | Week 2 (audio) | *(empty)* | platform.openai.com |
| `WHISPER_MODE` | Week 2 | `api` | `api` or `local` |
| `MAX_FILE_SIZE_MB` | No | `50` | — |
| `DEBUG` | No | `false` | — |
| `ENVIRONMENT` | No | `production` | `development` / `production` |

### requirements-agent (`05-agents/requirements-agent/.env`)

| Variable | Required | Default | Where to get |
|----------|----------|---------|--------------|
| `ANTHROPIC_API_KEY` | For real Claude output | *(empty = mock mode)* | console.anthropic.com |
| `CLAUDE_EXTRACTION_MODEL` | No | `claude-haiku-4-5-20251001` | — |
| `LOCAL_STORAGE_PATH` | Dev only | `/tmp/ade-data` | Same path as meeting-processor |
| `S3_BUCKET` | Prod only | `exotica-ade-data` | Same bucket as meeting-processor |
| `AWS_REGION` | Prod only | `ca-central-1` | — |
| `REQUIREMENTS_PROMPT_PATH` | No | *(auto-finds 01-prompts/ file)* | Path to prompt `.md` file |
| `GATE1_WEBHOOK_URL` | Week 4 (N8N) | *(empty = no webhook)* | Your N8N instance URL |
| `DEBUG` | No | `false` | — |
| `ENVIRONMENT` | No | `production` | — |

---

## Quick Setup — Minimum to Run Week 1

```bash
# 1. Clone (already done)
cd exotica-delivery-engine

# 2. Set up meeting-processor
cd 05-agents/meeting-processor
cp .env.example .env
# Edit .env — add ANTHROPIC_API_KEY if you want real cleaning (optional)
docker-compose up -d

# 3. Set up requirements-agent
cd ../requirements-agent
cp .env.example .env
# Edit .env — add same ANTHROPIC_API_KEY (optional)
docker-compose up -d

# 4. Verify both healthy
curl http://localhost:8001/health
curl http://localhost:8002/health

# 5. Run e2e test
cd ..
python test_e2e.py
```

**Without `ANTHROPIC_API_KEY`:** Both services work in mock mode. The transcript won't be cleaned and the PRD will be a mock. Set the key to get real output.

---

## Week 2 — What's Coming

The next commit builds:

- **Mode 1:** Add audio file upload (mp3/mp4/wav) to meeting-processor via OpenAI Whisper
- **Architecture Agent** (port 8003): reads approved PRD → Claude Sonnet → fills CLAUDE.md → creates GitHub repo
- **Claude Code Runner** (`run.sh`): clones repo → `claude --dangerously-skip-permissions` → opens PR
- **DevOps Brain** (port 8004): reads infra-spec.json → returns `DeploymentDecision` JSON
- **python-api.yml**: first reusable GitHub Actions workflow — full deploy pipeline

---

*Exotica IT Solutions | London, Ontario, Canada | ADE v1 | Internal confidential*
