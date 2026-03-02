# Requirements Agent Service

Exotica ADE — reads clean transcripts, extracts structured PRD JSON via Claude Haiku, manages Gate 1 approval.

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Service health check |
| POST | `/extract-requirements/{project_id}` | Run Claude Haiku extraction |
| GET | `/requirements/{project_id}` | Get stored PRD |
| POST | `/requirements/{project_id}/approve` | Gate 1 approval |
| POST | `/requirements/{project_id}/edit` | Manually correct PRD |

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

# 5. Gate 1 Approve
curl -X POST http://localhost:8002/requirements/2026-03-01-a1b2c3d4/approve \
  -H "Content-Type: application/json" \
  -d '{"approved_by": "Rohitash", "notes": "Looks good, proceed"}'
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
