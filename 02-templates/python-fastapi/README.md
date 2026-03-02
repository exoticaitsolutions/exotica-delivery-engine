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
pip install -r requirements-dev.txt aiosqlite
pytest --cov=app tests/
```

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
