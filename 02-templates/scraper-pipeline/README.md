# Exotica Scraper Pipeline Template

Production-ready Playwright + PostgreSQL scraper scaffold. Clone for every scraping project.

## Stack

- **Playwright** 1.49 (Chromium, async)
- **SQLAlchemy** 2.0 async + **Alembic** migrations
- **PostgreSQL** 16 (via asyncpg)
- **Loguru** logging with file rotation
- **pydantic-settings** config from env vars

## Quickstart

```bash
cp .env.example .env
docker-compose up
```

The scraper runs once and exits (ECS Scheduled Task pattern).

## Run Locally

```bash
pip install -r requirements.txt
playwright install chromium
python -m scraper.main
```

## Customise the Scraper

1. Edit `scraper/scrapers/example_scraper.py` — change `TARGET_URL`, selectors, `clean()` logic
2. Edit `scraper/models/scraped_item.py` — update schema to match your data
3. Edit `scraper/writers/db_writer.py` — update conflict key if needed
4. Run migration: `alembic revision --autogenerate -m "your schema" && alembic upgrade head`

## Project Structure

```
scraper/
  main.py           — Entry point, runs pipeline
  runner.py         — Orchestrates scrape → clean → write
  core/
    config.py       — Settings from env vars
    database.py     — SQLAlchemy session
    logging.py      — Loguru setup
  scrapers/
    base.py         — BaseScraper with Playwright context manager
    example_scraper.py  — Override this with your actual logic
  writers/
    db_writer.py    — INSERT with ON CONFLICT DO NOTHING
  models/
    scraped_item.py — SQLAlchemy model (replace/extend)
migrations/         — Alembic migrations
tests/              — pytest tests
```

## Deploy to AWS (ECS Scheduled Task)

Uses `ecs-scheduled-task` Terraform module. Runs on EventBridge cron — pay per run only.
See `04-devops/terraform-modules/ecs-scheduled-task/` in the ADE repo.
