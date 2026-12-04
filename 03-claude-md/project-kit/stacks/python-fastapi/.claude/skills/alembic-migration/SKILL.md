---
name: alembic-migration
description: Use when adding or changing a SQLAlchemy model or database table in this project. Covers model conventions, registering the model so Alembic sees it, and writing a migration that can be reviewed and rolled back.
---

# Models and Alembic migrations

## 1. Write the model

Create `app/models/<resource>.py`. Inherit from `Base` in `app.core.database`.
Follow the pattern in `app/models/example.py`:

- Table names plural snake_case (`order_items`), columns singular snake_case.
- `created_at` with `server_default=func.now()` and `updated_at` with
  `onupdate=func.now()`, both `DateTime(timezone=True)`.
- `nullable=False` unless the DATABASE SCHEMA in `CLAUDE.md` says otherwise.
- `index=True` on foreign keys and on columns used for filtering or sorting.
- Fixed value sets use `Enum`, not free text.

## 2. Register it

Import the model in `app/models/__init__.py`:

```python
from app.models.order import Order  # noqa: F401
```

`migrations/env.py` imports `app.models`, so a model missing from
`__init__.py` is invisible to autogenerate and the migration comes out empty.

## 3. Generate the migration

Autogenerate needs a running Postgres, which this session doesn't have. Write
the migration by hand in `migrations/versions/`:

- Filename: `<yyyymmdd>_<nnnn>_<description>.py`, for example
  `20260115_0002_add_orders_table.py`.
- Set `revision` and `down_revision` so the chain is linear. Check the newest
  existing file for its `revision` id.
- `upgrade()` creates tables, columns, indexes and constraints.
- `downgrade()` reverses exactly what `upgrade()` did, in reverse order.

## Rules

- Never edit a migration that already exists in the repo; add a new one.
- Adding a NOT NULL column to an existing table: add it nullable, backfill,
  then set NOT NULL, as separate steps.
- Don't drop or rename tables or columns that hold data unless `CLAUDE.md`
  says so. If you think one should go, use the `open-questions` skill.
- Tests use `Base.metadata.create_all` on SQLite, so they don't exercise the
  migration. Keep model and migration in step by reading both side by side.
