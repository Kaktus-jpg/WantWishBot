from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from wantwishbot.bot.database import engine as db_engine
from wantwishbot.bot.database import requests as req
from wantwishbot.bot.database.models import Base


@pytest.fixture()
async def memory_db(monkeypatch: pytest.MonkeyPatch):
    eng = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(eng, expire_on_commit=False)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    monkeypatch.setattr(db_engine, "async_session", session_factory)
    monkeypatch.setattr(req, "async_session", session_factory)
    yield
    await eng.dispose()


@pytest.mark.asyncio
async def test_wishlist_and_wish_lifecycle(memory_db) -> None:
    alice = await req.upsert_user(tg_id=101, first_name="Alice", username="alice")
    bob = await req.upsert_user(tg_id=202, first_name="Bob", username="bob")

    wl = await req.create_wishlist(alice.id, "ДР")
    renamed = await req.rename_wishlist(wl.id, alice.id, "День рождения")
    assert renamed is not None and renamed.title == "День рождения"

    w1 = await req.create_wish(alice.id, "Книга", wishlist_id=wl.id)
    w2 = await req.create_wish(alice.id, "Наушники", wishlist_id=wl.id)

    # Перестановка желаний
    assert await req.move_wishlist_item(wl.id, w2.id, "up") is True
    ordered = await req.get_wishlist_wishes(wl.id)
    assert [w.id for w in ordered] == [w2.id, w1.id]

    # Переименование желания и характеристики
    w1_renamed = await req.rename_wish(w1.id, alice.id, "Книга по Python")
    assert w1_renamed is not None and w1_renamed.title == "Книга по Python"

    f1 = await req.add_wish_field(w1.id, alice.id, "Цена", "1500")
    f2 = await req.add_wish_field(w1.id, alice.id, "Магазин", "Ozon")
    assert f1 is not None and f2 is not None
    assert await req.move_wish_field(w1.id, alice.id, f2.id, "up") is True

    # Бронирование подарка другом (и запрет бронировать своё)
    assert await req.reserve_wish(w1.id, alice.id) == "own"
    assert await req.reserve_wish(w1.id, bob.id) == "reserved"
    assert await req.reserve_wish(w1.id, bob.id) == "unreserved"
