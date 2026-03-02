# Meeting Processor Service

Exotica ADE — Week 1 service. Accepts MOM/transcript uploads, cleans via Claude Haiku, saves to S3.

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Service health check |
| POST | `/process-meeting` | Process MOM file or transcript text |
| GET | `/process-meeting/{project_id}/status` | Check project status |

## POST /process-meeting

**Option A — File upload (txt, pdf, docx):**
```bash
curl -X POST http://localhost:8001/process-meeting \
  -F "mom_file=@meeting-notes.pdf"
```

**Option B — Raw text:**
```bash
curl -X POST http://localhost:8001/process-meeting \
  -F "transcript_text=Meeting on March 1. Attendees: Rohit, Alice. We discussed..."
```

**Response:**
```json
{
  "project_id": "2026-03-01-a1b2c3d4",
  "clean_transcript": "## Meeting Details\n...",
  "input_type": "mom_upload",
  "word_count": 342,
  "storage_uri": "/tmp/ade-data/2026-03-01-a1b2c3d4/transcript.md"
}
```

## Quickstart

```bash
cp .env.example .env
# Edit .env — add ANTHROPIC_API_KEY
docker-compose up
```

API: http://localhost:8001 | Docs: http://localhost:8001/docs

## Run Tests

```bash
pip install -r requirements.txt
pytest --cov=app tests/ -v
```

## Storage Mode

- **Local dev** (default): Set `LOCAL_STORAGE_PATH=/tmp/ade-data` — saves files to local disk
- **Production**: Remove `LOCAL_STORAGE_PATH` — uses real S3 bucket `exotica-ade-data`

## Files Saved Per Project

```
{project_id}/
  original-input.{ext}   <- original uploaded file
  transcript.md          <- Claude-cleaned structured transcript
  metadata.json          <- project_id, input_type, word_count, timestamps
  llm-calls.jsonl        <- model, tokens_in, tokens_out, cost_usd, latency_ms
```
