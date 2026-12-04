# Requirements Agent Service

Exotica ADE — reads clean transcripts, extracts structured PRD JSON via Claude Haiku, manages Gate 1 approval.

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Service health check |
| POST | `/extract-requirements/{project_id}` | Run Claude Haiku extraction |
| GET | `/requirements/{project_id}` | Get stored PRD |
| POST | `/requirements/{project_id}/approve` | Gate 1 approval (body: `content_sha256` from GET; approver = token owner) |
| POST | `/requirements/{project_id}/edit` | Manually correct PRD (any approval becomes stale) |
| POST | `/requirements/{project_id}/open-questions/{id}` | Answer an open question, or accept its assumption |

Every endpoint except `/health` needs `Authorization: Bearer <ADE token>`
(hashes in `ADE_API_TOKENS`). Below, `AUTH="Authorization: Bearer $ADE_API_TOKEN"`.

## Quickstart

```bash
cp .env.example .env
# Add ANTHROPIC_API_KEY and LOCAL_STORAGE_PATH pointing to same dir as meeting-processor
docker-compose up
```

API: http://localhost:8002 | Docs: http://localhost:8002/docs

## Full Flow

```bash
# 1. Process MOM (meeting-processor — port 8001)
curl -X POST http://localhost:8001/process-meeting \
  -F "mom_file=@your-meeting-notes.pdf"
# → { "project_id": "2026-03-01-a1b2c3d4", ... }

# 2. Extract requirements (this service — port 8002)
curl -X POST http://localhost:8002/extract-requirements/2026-03-01-a1b2c3d4
# → { "requirements": { "project_type": "python-api", ... } }

# 3. Review PRD
curl http://localhost:8002/requirements/2026-03-01-a1b2c3d4

# 4. Edit if needed
curl -X POST http://localhost:8002/requirements/2026-03-01-a1b2c3d4/edit \
  -H "Content-Type: application/json" \
  -d '{"requirements": {...corrected PRD...}}'

# 5. Resolve each open question (an answer, or {"accept_assumption": true})
curl -X POST http://localhost:8002/requirements/2026-03-01-a1b2c3d4/open-questions/OQ-001 \
  -H "$AUTH" -H "Content-Type: application/json" -d '{"answer": "..."}'

# 6. Gate 1 approve: send content_sha256 from the GET you reviewed.
#    409 if the PRD changed since, or open questions are unresolved.
curl -X POST http://localhost:8002/requirements/2026-03-01-a1b2c3d4/approve \
  -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"content_sha256": "<from GET>", "notes": "Looks good, proceed"}'
```

## Storage (per project_id)

```
{project_id}/
  transcript.md                ← written by meeting-processor
  requirements.json            ← written by /extract-requirements
  requirements-approved.json   ← written by /approve (Gate 1)
  llm-calls.jsonl              ← appended on every Claude call
```

## LLM Cost Logging

Every Claude Haiku call appends to `{project_id}/llm-calls.jsonl`:
```json
{"service":"requirements-agent","model":"claude-haiku-4-5-20251001","tokens_in":1200,"tokens_out":800,"cost_usd":0.001300,"latency_ms":2340}
```

## Run Tests

```bash
pip install -r requirements.txt
pytest --cov=app tests/ -v
```
