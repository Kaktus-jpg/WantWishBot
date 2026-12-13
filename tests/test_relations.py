from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from wantwishbot.db import engine as db_engine
from wantwishbot.db import repositories as repo
from wantwishbot.db.models import Base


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
async def test_follow_mutual_and_unfollow_lifecycle(memory_db) -> None:
    alice = await repo.upsert_user(tg_id=1, first_name="Alice")
    bob = await repo.upsert_user(tg_id=2, first_name="Bob")

    assert await repo.get_relation_status(alice.id, bob.id) == "none"

    # Односторонняя подписка: Alice -> Bob
    assert await repo.follow_user(alice.id, bob.id) == "following"
    assert await repo.get_relation_status(alice.id, bob.id) == "following"
    assert await repo.get_relation_status(bob.id, alice.id) == "follower"

    alice_rel = await repo.get_relations_summary(alice.id)
    bob_rel = await repo.get_relations_summary(bob.id)
    assert [u.id for u in alice_rel.following] == [bob.id]
    assert alice_rel.friends == []
    assert [u.id for u in bob_rel.followers] == [alice.id]
    assert bob_rel.friends == []

    # Ответная подписка: Bob -> Alice => становятся взаимными друзьями
    assert await repo.follow_user(bob.id, alice.id) == "friends"
    assert await repo.get_relation_status(alice.id, bob.id) == "friends"
    assert await repo.get_relation_status(bob.id, alice.id) == "friends"

    alice_rel = await repo.get_relations_summary(alice.id)
    assert [u.id for u in alice_rel.friends] == [bob.id]
    assert alice_rel.following == []
    assert alice_rel.followers == []

    # Отписка: Alice отписывается от Bob => Bob остаётся подписчиком Alice
    await repo.unfollow_user(alice.id, bob.id)
    assert await repo.get_relation_status(alice.id, bob.id) == "follower"
    assert await repo.get_relation_status(bob.id, alice.id) == "following"


@pytest.mark.asyncio
async def test_public_wishlist_visible_only_to_mutual_friends(memory_db) -> None:
    alice = await repo.upsert_user(tg_id=10, first_name="Alice")
    bob = await repo.upsert_user(tg_id=20, first_name="Bob")

    pub_wl = await repo.create_wishlist(alice.id, "Публичный")
    await repo.toggle_wishlist_public(pub_wl.id, alice.id)
    link_wl = await repo.create_wishlist(alice.id, "По ссылке")

    # Односторонняя подписка Bob -> Alice не открывает публичный вишлист
    await repo.follow_user(bob.id, alice.id)
    assert await repo.get_shared_wishlists_of_friend(bob.id, alice.id) == []

    # Открытый по ссылке вишлист виден
    await repo.record_shared_access(bob.id, link_wl.id)
    visible = await repo.get_shared_wishlists_of_friend(bob.id, alice.id)
    assert [w.id for w in visible] == [link_wl.id]

    # Взаимная дружба открывает и публичный вишлист
    await repo.add_mutual_friends(alice.id, bob.id)
    visible_friends = await repo.get_shared_wishlists_of_friend(bob.id, alice.id)
    assert [w.id for w in visible_friends] == [pub_wl.id, link_wl.id]
