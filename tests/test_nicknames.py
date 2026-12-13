from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import Base
from wantwishbot.db.repositories.nicknames import (
    delete_contact_nickname,
    format_contact_label,
    get_contact_nickname,
    get_contact_nicknames_map,
    set_contact_nickname,
)
from wantwishbot.db.repositories.users import upsert_user


@pytest.fixture
async def memory_db(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(db_engine, "async_session", session_factory)
    yield
    await engine.dispose()


async def test_contact_nickname_crud_and_formatting(memory_db) -> None:
    alice = await upsert_user(
        tg_id=301, first_name="Алиса", last_name=None, username="alice"
    )
    bob = await upsert_user(
        tg_id=302, first_name="Борис", last_name="Иванов", username="bob"
    )

    assert await get_contact_nickname(alice.id, bob.id) is None
    assert format_contact_label(bob, None) == "Борис Иванов (@bob)"

    saved = await set_contact_nickname(alice.id, bob.id, "  Брат Боря  ")
    assert saved == "Брат Боря"
    assert await get_contact_nickname(alice.id, bob.id) == "Брат Боря"
    assert (
        format_contact_label(bob, saved) == "Брат Боря (Борис Иванов (@bob))"
    )

    nick_map = await get_contact_nicknames_map(alice.id, [bob.id])
    assert nick_map == {bob.id: "Брат Боря"}

    assert await delete_contact_nickname(alice.id, bob.id) is True
    assert await get_contact_nickname(alice.id, bob.id) is None
