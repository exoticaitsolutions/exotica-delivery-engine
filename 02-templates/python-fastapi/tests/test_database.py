"""get_db commits on success and rolls back on error; models map to tables."""

import pytest
from sqlalchemy import func, select

from app.core import database
from app.models.example import ExampleItem


async def test_get_db_commits_on_success(session_factory, monkeypatch):
    monkeypatch.setattr(database, "AsyncSessionLocal", session_factory)
    generator = database.get_db()
    session = await anext(generator)
    session.add(ExampleItem(name="kept"))
    with pytest.raises(StopAsyncIteration):
        await anext(generator)

    async with session_factory() as check:
        assert await check.scalar(select(func.count()).select_from(ExampleItem)) == 1


async def test_get_db_rolls_back_on_error(session_factory, monkeypatch):
    monkeypatch.setattr(database, "AsyncSessionLocal", session_factory)
    generator = database.get_db()
    session = await anext(generator)
    session.add(ExampleItem(name="discarded"))
    await session.flush()
    with pytest.raises(ValueError):
        await generator.athrow(ValueError("handler failed"))

    async with session_factory() as check:
        assert await check.scalar(select(func.count()).select_from(ExampleItem)) == 0


def test_example_item_repr():
    assert repr(ExampleItem(id=7, name="widget")) == "<ExampleItem id=7 name='widget'>"
