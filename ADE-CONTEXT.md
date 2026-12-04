# Exotica ADE — Master Context File
# Paste this at the start of any new Claude conversation to restore full context.
# Last updated: March 2026 | Owner: Rohit Sharma, CTO

---

## WHO I AM

**Rohit Sharma** — CTO at Exotica IT Solutions, London Ontario Canada.  
16+ years engineering experience. Lead architecture, delivery, and team.  
Building this system solo first, then handing to the team.

---

## WHAT WE ARE BUILDING

**Exotica Autonomous Delivery Engine (ADE)**  
An internal platform that takes a client discovery call recording and produces a running, deployed product on AWS — with only 3 human approval gates in between. Every piece lives in one private GitHub repo and serves every future Exotica project forever.

**The core value:**  
Discovery call Monday → deployed prototype Friday. Zero repeated setup work.

---

## MEETING PROCESSOR — INPUT MODES

The Meeting Processor Service accepts 3 input modes:

**Mode 1 — Upload audio file (mp3, mp4, m4a, wav)**
- POST /process-meeting with multipart file upload
- Runs through Whisper API → transcript → clean → save to S3

**Mode 2 — Upload MOM / transcript text (txt, pdf, docx)**
- POST /process-meeting with file upload or raw text field
- Skips Whisper entirely — text is already human-written
- Still runs through cleaning pipeline: structure, label speakers if possible
- MOM text is often cleaner than auto-transcribed audio — treat it as higher quality input
- Extract key sections: attendees, discussion points, decisions, action items

**Mode 3 — Live recording (browser/desktop)**
- Browser: MediaRecorder API captures mic in real-time
- Audio chunks streamed to POST /process-meeting/stream
- Whisper processes in near-real-time (chunk by chunk, every 30 seconds)
- Final transcript assembled and cleaned on meeting end
- UI shows live transcript preview as meeting progresses
- Requires a lightweight web UI (can be part of internal dashboard)

**Endpoint design:**
```
POST /process-meeting
  Body options:
    { "audio_file": <file upload> }           ← Mode 1
    { "transcript_text": "raw text..." }      ← Mode 2 text paste
    { "mom_file": <txt/pdf/docx upload> }     ← Mode 2 file upload

POST /process-meeting/stream                  ← Mode 3 live recording
  Accepts chunked audio via WebSocket or multipart stream
  Returns: { "partial_transcript": "..." } per chunk
  On end: returns full project_id + clean_transcript

GET /process-meeting/{project_id}/status      ← Check processing status
```

**MOM file handling specifics:**
- PDF: extract text via pypdf or pdfplumber
- DOCX: extract via python-docx
- TXT: read directly
- After extraction: run through same cleaning + structuring prompt as audio transcripts
- Flag in metadata: input_type = "audio" | "mom_upload" | "live_recording"
- Store original file to S3: s3://exotica-ade-data/{project_id}/original-input.*

**Live recording UI (add to internal dashboard Week 4):**
- "Start Recording" button → browser requests mic permission
- Live waveform display + rolling transcript preview
- "Stop + Process" button → sends final audio → triggers pipeline
- Option to review/edit transcript before Gate 1

**Repo:** `github.com/exoticaitsolutions/exotica-delivery-engine` (public as of 2026-12-03; should be private)

---

## THE FULL PIPELINE

```
Discovery call recording
    |
    v
Meeting Processor Service (FastAPI) — 3 input modes:
    → Mode 1: Upload audio file → Whisper transcription (OpenAI API / self-hosted)
    → Mode 2: Upload MOM/transcript (txt, pdf, docx) → extract text → clean
    → Mode 3: Live recording via browser → stream to Whisper → real-time transcript
    → All modes output: clean transcript + project_id saved to S3
    → project_id = f"{datetime.date.today()}-{uuid.uuid4().hex[:8]}"
    → Metadata flag: input_type = audio | mom_upload | live_recording

    |
    v
Requirements Agent Service (FastAPI)
    → Claude Haiku reads transcript + requirements-extraction prompt
    → Outputs structured PRD JSON
    → Saved to S3: s3://exotica-ade-data/{project_id}/requirements.json
    |
    v  *** GATE 1: Rohitash reviews PRD, edits, approves (2 min) ***
    |
    v
Architecture Agent Service (FastAPI)
    → Claude Sonnet reads PRD + architecture-generation prompt
    → Selects correct project template
    → Fills master CLAUDE.md template with project-specific values
    → Creates GitHub repo via gh CLI from correct template repo
    → Commits CLAUDE.md to new repo
    → Saves infra-spec.json to S3
    |
    v  *** GATE 2: TL reviews architecture blueprint, approves (10 min) ***
    |
    v
Claude Code Runner (bash script)
    → Clones repo, creates feat/initial-scaffold branch
    → Runs: claude --dangerously-skip-permissions "Build as per CLAUDE.md..."
    → Opens GitHub PR with completed scaffold + DECISIONS.md
    |
    v  *** GATE 3: Engineer reviews PR, approves (15-30 min) ***
    |
    v
DevOps Brain Service (FastAPI)
    → Reads infra-spec.json from S3 (priority 1)
    → Falls back to repo scan + Claude Haiku classification
    → Returns DeploymentDecision JSON
    |
    v
GitHub Actions (reusable workflow from exotica-delivery-engine repo)
    → test → assume-role → build+tag → ECR push → terraform → deploy
    → healthcheck → auto-rollback on fail → Slack notify
    |
    v
N8N Orchestrator
    → Wires every service + gate together via webhooks
    → Posts Slack notifications at every step
    |
    v
LIVE ON AWS
    Slack: "Project X deployed to https://... Est cost: $X/month"
```

---

## AWS ACCOUNT MODEL

**Option B — strictly enforced.**

- **Client projects:** deploy INTO client's own AWS account
- **Internal projects:** deploy into Exotica's own AWS account
- **No client credentials ever stored in Exotica systems**

**Cross-account pattern:**
```
Client creates IAM Role: ExoticaDeployRole
Trust policy: allows Exotica AWS account ID to assume it
External ID: exotica-{client-name}
Permissions: ECS, ECR, RDS, S3, CloudFront, SecretsManager, IAM

GitHub Actions assumes this role per deploy:
- name: Assume client AWS role
  uses: aws-actions/configure-aws-credentials@v4
  with:
    role-to-assume: arn:aws:iam::CLIENT_ACCOUNT_ID:role/ExoticaDeployRole
    role-external-id: exotica-CLIENT_NAME
    aws-region: AWS_REGION
    role-session-name: ExoticaDeploy
```

Client CloudFormation template lives in: `07-aws-setup/client-deploy-role.json`  
Setup instructions live in: `07-aws-setup/setup-instructions.md`

---

## REPO STRUCTURE

```
exotica-delivery-engine/
├── 01-prompts/
│   ├── requirements-extraction-v1-DATE.md   ← Claude Haiku prompt
│   └── architecture-generation-v1-DATE.md   ← Claude Sonnet prompt
├── 02-templates/
│   ├── python-fastapi/     ← Base FastAPI scaffold
│   ├── nextjs-frontend/    ← Next.js 14 + TypeScript + Tailwind
│   ├── scraper-pipeline/   ← Playwright/Scrapy + DB writer
│   └── fullstack/          ← Both combined
├── 03-claude-md/
│   └── CLAUDE.md.master-template
├── 04-devops/
│   ├── github-workflows/   ← Reusable GitHub Actions per project type
│   └── terraform-modules/  ← IaC modules per project type
├── 05-agents/
│   ├── meeting-processor/
│   ├── requirements-agent/
│   ├── architecture-agent/
│   ├── devops-brain/
│   ├── claude-code-runner/
│   └── internal-dashboard/
├── 06-orchestrator/        ← N8N config/exports
├── 07-aws-setup/
│   ├── client-deploy-role.json
│   └── setup-instructions.md
└── ADE-CONTEXT.md          ← This file
```

---

## AI MODEL DECISIONS

| Task | Model | Why |
|------|-------|-----|
| Requirements extraction | Claude Haiku | Structured extraction, 25x cheaper than Sonnet |
| Architecture generation | Claude Sonnet | Complex reasoning, CLAUDE.md generation |
| DevOps repo classification | Claude Haiku | Classification task, cheap |
| Dockerfile generation | Claude Haiku | Template generation, cheap |
| Claude Code (scaffold) | Claude (via CLI) | Runs autonomously against CLAUDE.md |

**LLM cost logging:** Every Claude API call logs: model, tokens_in, tokens_out, cost_usd, latency_ms  
**Saved to:** `s3://exotica-ade-data/{project_id}/llm-calls.jsonl`  
**Cache:** Hash transcript/PRD — skip API call if same input seen before

---

## COMPUTE DECISION RULES

These rules are baked into the architecture-generation prompt and DevOps brain:

```
Scheduled/batch workload              → fargate-scheduled-task  (pay per run)
Event-driven, execution < 15 min     → lambda                   (pay per invocation)
Event-driven, execution > 15 min     → fargate-on-demand
Always-on API, < 100 req/day         → lambda + api-gateway
Always-on API, 100-10K req/day       → fargate-service
Always-on API, > 10K req/day         → fargate-service + auto-scaling
Static or SSR frontend               → s3-cloudfront or app-runner
AI agent / RAG (long inference)      → fargate-service (high RAM, 2-4GB)
```

---

## PROJECT TYPE CLASSIFICATION

```
python-api          FastAPI/Django, requirements.txt, REST routes, no scraping libs
scraper-pipeline    scrapy/playwright/selenium/bs4, scheduler, DB write logic
fullstack           frontend/ + backend/ folders, docker-compose with 2+ services
frontend            package.json, Next.js/React/Vue, no backend
ai-agent            langchain/langgraph/openai imports, vector DB config
voice-bot           vapi/retell/bland, twilio, audio processing, webhooks
data-pipeline       airflow/prefect/dagster, pandas, heavy transforms
dashboard           streamlit/metabase/grafana, chart libs, read-only data
automation          n8n exports, workflow JSON, no custom runtime
```

---

## COST OPTIMISATION RULES

All hardcoded into Terraform modules — non-negotiable:

- **ECS:** `use_spot=true` mixes 70% Fargate Spot + 30% On-demand. Default `false` for client-facing prod.
- **RDS:** Always `t4g` (ARM Graviton) — 20% cheaper than t3, identical performance
- **RDS:** `multi_az=false` for staging, `true` for production
- **CloudFront:** `PriceClass_100` (US + EU) unless client is global
- **Internal projects:** Shared ALB + shared RDS instance — one per Exotica account, not per project
- **All resources:** Tags enforced — `project`, `client`, `environment`, `managed-by=terraform`
- **S3:** Intelligent-Tiering on all buckets, lifecycle policies on ECR (keep last 10 images)
- **Terraform state:** S3 bucket `exotica-terraform-state` + DynamoDB table `terraform-state-lock`

**Monthly cost targets:**
```
Exotica internal AWS base:   $80-120/month (N8N + dashboard + shared infra)
Python API (client):         $40-80/month
Scraper pipeline:            $20-50/month
AI Agent / RAG:              $60-150/month + LLM costs
Frontend only:               $5-15/month
Full-stack:                  $80-180/month
ADE system itself:           $100-180/month to operate
```

---

## TERRAFORM MODULES (build order)

```
modules/ecr-repo/              Needed by all — build first
modules/ecs-service/           Always-on Fargate + shared ALB listener rule
modules/ecs-scheduled-task/    Scraper with EventBridge cron
modules/rds-postgres/          t4g ARM, multi_az configurable
modules/s3-cloudfront/         Static frontend
modules/lambda-function/       Lambda + API Gateway
modules/shared-alb-listener/   Adds rule to existing ALB (internal projects)
modules/shared-rds-database/   New DB on existing RDS instance (internal projects)
```

---

## GITHUB ACTIONS WORKFLOWS (build order)

```
python-api.yml          test → assume-role → build → ECR push → terraform → ECS deploy → health → rollback → slack
scraper-task.yml        same but deploys ECS Scheduled Task
frontend-static.yml     npm build → S3 sync → CloudFront invalidation
fullstack.yml           parallel: python-api + frontend-static
ai-agent.yml            same as python-api but 2048MB+ RAM ECS task
lambda-function.yml     test → package → Lambda update
```

**Per-project setup = 5 GitHub repo variables + 3 lines in deploy.yml:**
```yaml
CLIENT_AWS_ACCOUNT_ID, CLIENT_NAME, AWS_REGION, APP_NAME, ENVIRONMENT

uses: exoticaitsolutions/exotica-delivery-engine/.github/workflows/python-api.yml@master
with: { app_name: my-project, environment: production }
secrets: inherit
```

---

## CLAUDE.md STANDARDS

Every project CLAUDE.md must have these sections (filled by Architecture Agent):

1. PROJECT OVERVIEW — what, who uses it, why it exists
2. TECH STACK — non-negotiable Exotica standard choices
3. FOLDER STRUCTURE — exact structure, file by file
4. DATABASE SCHEMA — tables, fields, types, relationships, indexes
5. API CONTRACT — every endpoint: method, path, request, response, status codes
6. BUSINESS LOGIC RULES — numbered, must implement correctly
7. CODING STANDARDS — naming, error handling, logging pattern
8. ENVIRONMENT VARIABLES — complete list, required vs optional
9. DEFINITION OF DONE — tests written, migrations run, docker starts, README complete
10. OUT OF SCOPE — explicit numbered list

**Always at the top of every CLAUDE.md:**
```
You are building a production system, not a prototype.
Do NOT ask questions. Make decisions, document them in DECISIONS.md.
Follow the API contract exactly. Do not invent endpoints.
Write pytest tests for every endpoint and every model method.
Every function needs a docstring. Every module needs a header comment.
If something is ambiguous: choose the simpler option, note it in DECISIONS.md.
```

---

## N8N WORKFLOWS (5 total)

```
1. Audio uploaded to S3 → trigger meeting-processor → Slack: "New project: {project_id}"
2. Gate 1 approved → trigger requirements-agent → Slack: "PRD ready: {link}"
3. Gate 2 approved → trigger architecture-agent → GitHub repo created → Slack notify
4. PR merged (Gate 3 GitHub webhook) → trigger devops-brain → trigger GitHub Actions
5. Deploy complete → Slack #deployments: "Project X live at https://... $X/month"
```

N8N deployed on Exotica internal AWS using `ecs-service` module. `use_spot=false` — must be reliable.

---

## S3 DATA STRUCTURE

All ADE data in one bucket: `s3://exotica-ade-data/`

```
{project_id}/transcript.md
{project_id}/requirements.json
{project_id}/requirements-approved.json
{project_id}/architecture/CLAUDE.md
{project_id}/architecture/infra-spec.json
{project_id}/architecture/api-contract.json
{project_id}/architecture/blueprint.md
{project_id}/llm-calls.jsonl
```

---

## 4-WEEK BUILD PLAN (current status — update as you progress)

```
WEEK 1: Foundation + Intelligence Layer
  [ ] Repo structure committed
  [ ] 07-aws-setup/ — client IAM role template + instructions
  [ ] All 3 scaffold templates pass docker-compose up
  [ ] Requirements extraction prompt — 5+ refinement cycles on past projects
  [ ] Master CLAUDE.md template — tested with Claude Code
  [ ] Architecture generation prompt — outputs valid infra-spec JSON
  [ ] Meeting Processor service — all 3 input modes working (audio upload, MOM upload, live recording stream)
  [ ] Requirements Agent service — Gate 1 endpoint working

WEEK 2: Architecture Agent + Claude Code + DevOps Brain + Workflows
  [ ] Architecture Agent — creates GitHub repo, commits CLAUDE.md automatically
  [ ] Claude Code Runner — opens PR with scaffold after Gate 2
  [ ] DevOps Brain — reads infra-spec.json, returns DeploymentDecision
  [ ] python-api.yml workflow — full pipeline end-to-end on real project
  [ ] Cross-account role assumption working in GitHub Actions

WEEK 3: Terraform Modules + Full Pipeline Test
  [ ] Terraform state backend — S3 + DynamoDB configured
  [ ] All 6 core Terraform modules built and tested
  [ ] Full pipeline end-to-end on real internal project
  [ ] Cost validated: actual within 20% of infra-spec estimate
  [ ] All resources tagged correctly in Cost Explorer

WEEK 4: N8N + Dashboard + First Client + Team Handoff
  [ ] N8N deployed, all 5 workflows active
  [ ] Streamlit dashboard showing real cost and pipeline data
  [ ] First real client project through full pipeline
  [ ] Time savings documented vs manual process
  [ ] Team runbook written + Loom walkthrough recorded
  [ ] First team member onboarded
```

---

## KEY DOCUMENTS (stored locally and in outputs)

- `Exotica_ADE_Build_Roadmap.docx` — 4-week step-by-step execution plan
---

## HOW TO USE THIS FILE IN A NEW CLAUDE CONVERSATION

Start with:
> "I'm Rohitash, CTO at Exotica IT Solutions. I'm building the ADE system.
> Here's the full context: [paste this file]
> I'm currently on Week X, working on [specific component].
> I need help with [specific problem]."

Claude will have full context instantly. No re-explaining needed.

---

*Keep this file updated as you build. Add decisions made, problems solved, things that changed.*
*This file is your persistent memory across Claude conversations.*
