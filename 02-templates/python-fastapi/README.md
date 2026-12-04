# Exotica Python FastAPI Template

Production-ready FastAPI scaffold. Clone this for every new Python API project.

## Stack

- **FastAPI** 0.115 + **Uvicorn**
- **SQLAlchemy** 2.0 async + **Alembic** migrations
- **PostgreSQL** 16 (via asyncpg)
- **Loguru** structured logging
- **Pydantic v2** settings
- **pytest** + **pytest-asyncio** tests

## Quickstart

```bash
cp .env.example .env
docker-compose up
```

API: http://localhost:8000
Docs: http://localhost:8000/docs
Health: http://localhost:8000/health

## Run Tests

```bash
pip install -r requirements-dev.txt
pre-commit install          # ruff and the .env block on every commit
ruff check . && ruff format --check .
pytest --cov                # fails under 80% coverage (pyproject.toml)
```

## Configuration

`app/core/config.py` reads environment variables (and `.env`, `.env.<APP_ENV>`
locally). On AWS, 06-platform sets `APP_ENV`, `LOG_FORMAT`, `DB_HOST`,
`DB_PORT`, `DB_NAME`, and `DB_USER`/`DB_PASSWORD` from Secrets Manager; the
database URL is built from those. Locally you can set `DATABASE_URL` instead.
In `prod` the app refuses to start with `DEBUG=true`, a placeholder
`SECRET_KEY` or `CORS_ORIGINS=["*"]`.

## Add a Migration

```bash
alembic revision --autogenerate -m "describe your change"
alembic upgrade head
```

## Project Structure

```
app/
  main.py          — FastAPI app, middleware, exception handler
  core/
    config.py      — Settings from env vars
    database.py    — SQLAlchemy engine + session
    logging.py     — Loguru config
  api/
    routes.py      — Router registration
    endpoints/
      health.py    — GET /health
  models/
    example.py     — Example SQLAlchemy model
migrations/        — Alembic migrations
tests/             — pytest tests
```
