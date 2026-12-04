---
name: fastapi-endpoint
description: Use when adding or changing an API endpoint in this FastAPI project. Covers where the router, schemas, service logic and tests go, and the conventions reviewers check for.
---

# Adding a FastAPI endpoint

The project follows the Exotica python-fastapi template. Keep to its layout.

## Where things go

| Piece | Location |
|---|---|
| Router module, one per resource | `app/api/endpoints/<resource>.py` with `router = APIRouter()` |
| Router registration | `app/api/routes.py`: `router.include_router(<resource>.router, prefix="/<resources>", tags=["<resources>"])` |
| Request and response models | `app/schemas/<resource>.py`, Pydantic v2 |
| Business logic | `app/services/<resource>_service.py`, plain async functions taking an `AsyncSession` |
| Database model | `app/models/<resource>.py` (see the `alembic-migration` skill) |
| Tests | `tests/test_<resource>.py` |

## Rules

- Match the API CONTRACT section of `CLAUDE.md` exactly: path, method, fields,
  status codes. Don't add endpoints it doesn't list.
- Resource paths are plural and lowercase with hyphens: `/order-items`.
- Status codes: 201 for create, 204 for delete with no body, 404 when the record
  doesn't exist, 409 for duplicates, 422 for semantic validation errors.
- Get the session with `db: AsyncSession = Depends(get_db)` from
  `app.core.database`. Keep endpoint functions thin: validate, call the
  service, map the result.
- Declare `response_model` on every route so responses are filtered.
- Validate all input with Pydantic field constraints (`max_length`, `ge`,
  patterns). Never build SQL from strings.
- Log with `from loguru import logger`. Never log request bodies, tokens or
  personal data.
- Every function gets a docstring. Every module gets a header docstring.
- If the contract leaves a business rule open (who may access what, limits,
  pricing), use the `open-questions` skill rather than guessing.

## Tests

Use the `client` fixture from `tests/conftest.py`. It runs the app against an
in-memory SQLite database, so tests need no running services.

```python
@pytest.mark.asyncio
async def test_create_order_returns_201(client: AsyncClient):
    """POST /orders creates an order and returns it."""
    response = await client.post("/orders", json={"customer_name": "Acme", "total_cents": 1200})
    assert response.status_code == 201
    assert response.json()["customer_name"] == "Acme"
```

For each endpoint cover: the success path, one validation failure (422), and
not-found (404) where an id is involved.

Run `pytest -q` before you finish. If tests fail and you can't fix them, say so
in `DECISIONS.md`; don't delete or skip the failing test.
