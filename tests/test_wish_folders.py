from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from wantwishbot.db import engine as db_engine
from wantwishbot.db import repositories as repo
from wantwishbot.db.models import Base
from wantwishbot.db.repositories import wish_folders as folders


@pytest.fixture()
async def memory_db(monkeypatch: pytest.MonkeyPatch):
    eng = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(eng, expire_on_commit=False)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    monkeypatch.setattr(db_engine, "async_session", session_factory)
    yield
    await eng.dispose()


@pytest.mark.asyncio
async def test_folders_lifecycle(memory_db) -> None:
    owner = await repo.upsert_user(tg_id=1, first_name="Ann", username="ann")
    other = await repo.upsert_user(tg_id=2, first_name="Bob", username="bob")
    w1 = await repo.create_wish(owner.id, "Книга")
    w2 = await repo.create_wish(owner.id, "Наушники")
    foreign = await repo.create_wish(other.id, "Чужое")

    books = await folders.create_folder(owner.id, "Книги")
    gifts = await folders.create_folder(owner.id, "Подарки")

    assert await folders.add_wishes_to_folder(books.id, owner.id, [w1.id, w2.id]) == 2
    # Одно желание может лежать в нескольких папках
    assert await folders.add_wishes_to_folder(gifts.id, owner.id, [w1.id]) == 1
    # Дубликаты и чужие желания пропускаются
    assert await folders.add_wishes_to_folder(gifts.id, owner.id, [w1.id]) == 0
    assert await folders.add_wishes_to_folder(gifts.id, owner.id, [foreign.id]) == 0
    assert [w.id for w in await folders.get_folder_wishes(books.id)] == [w1.id, w2.id]

    renamed = await folders.rename_folder(books.id, owner.id, "Литература")
    assert renamed is not None and renamed.title == "Литература"
    assert await folders.rename_folder(books.id, other.id, "Взлом") is None

    # Одни и те же характеристики сразу нескольким желаниям
    assert (
        await folders.add_fields_to_wishes(
            owner.id, [w1.id, w2.id, foreign.id], [("Цена", "100"), ("Магазин", "Ozon")]
        )
        == 2
    )
    wish = await repo.get_wish_by_id(w1.id)
    assert wish is not None
    assert [f.name for f in wish.fields] == ["Цена", "Магазин"]
    foreign_wish = await repo.get_wish_by_id(foreign.id)
    assert foreign_wish is not None and foreign_wish.fields == []

    assert await folders.remove_wish_from_folder(gifts.id, owner.id, w1.id) is True
    assert await folders.get_folder_wishes(gifts.id) == []

    # Удаление папки не удаляет желания
    assert await folders.delete_folder(books.id, other.id) is None
    assert await folders.delete_folder(books.id, owner.id) is not None
    assert await repo.get_wish_by_id(w1.id) is not None
    assert [f.id for f in await folders.get_user_folders(owner.id)] == [gifts.id]
