from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import Base
from wantwishbot.db.repositories.relations import (
    add_mutual_friends,
    get_shared_wishlists_of_friend,
)
from wantwishbot.db.repositories.users import upsert_user
from wantwishbot.db.repositories.wishlist_access import (
    get_wishlist_viewers,
    is_user_restricted_from_wishlist,
    toggle_wishlist_user_restriction,
)
from wantwishbot.db.repositories.wishlists import (
    create_wishlist,
    record_shared_access,
    toggle_wishlist_public,
)


@pytest.fixture
async def memory_db(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(db_engine, "async_session", session_factory)
    yield
    await engine.dispose()


async def test_public_wishlist_restrict_specific_friend(memory_db) -> None:
    alice = await upsert_user(
        tg_id=401, first_name="Алиса", last_name=None, username="alice"
    )
    bob = await upsert_user(
        tg_id=402, first_name="Борис", last_name=None, username="bob"
    )
    carol = await upsert_user(
        tg_id=403, first_name="Карина", last_name=None, username="carol"
    )

    await add_mutual_friends(alice.id, bob.id)
    await add_mutual_friends(alice.id, carol.id)

    wl = await create_wishlist(alice.id, "День рождения")
    await toggle_wishlist_public(wl.id, alice.id)

    viewers = await get_wishlist_viewers(wl.id, alice.id)
    assert {v.user.id for v in viewers} == {bob.id, carol.id}
    assert all(not v.is_restricted for v in viewers)

    restricted = await toggle_wishlist_user_restriction(wl.id, bob.id)
    assert restricted is True
    assert await is_user_restricted_from_wishlist(wl.id, bob.id) is True

    bob_wls = await get_shared_wishlists_of_friend(bob.id, alice.id)
    carol_wls = await get_shared_wishlists_of_friend(carol.id, alice.id)
    assert bob_wls == []
    assert [w.id for w in carol_wls] == [wl.id]

    unrestricted = await toggle_wishlist_user_restriction(wl.id, bob.id)
    assert unrestricted is False
    bob_wls_after = await get_shared_wishlists_of_friend(bob.id, alice.id)
    assert [w.id for w in bob_wls_after] == [wl.id]


async def test_private_wishlist_restrict_link_viewer(memory_db) -> None:
    alice = await upsert_user(
        tg_id=404, first_name="Алиса", last_name=None, username="alice2"
    )
    dave = await upsert_user(
        tg_id=405, first_name="Давид", last_name=None, username="dave"
    )

    wl = await create_wishlist(alice.id, "Секретный")
    await record_shared_access(dave.id, wl.id)

    viewers = await get_wishlist_viewers(wl.id, alice.id)
    assert len(viewers) == 1
    assert viewers[0].user.id == dave.id
    assert viewers[0].source == "link"
    assert viewers[0].is_restricted is False

    await toggle_wishlist_user_restriction(wl.id, dave.id)
    assert await is_user_restricted_from_wishlist(wl.id, dave.id) is True
    assert await get_shared_wishlists_of_friend(dave.id, alice.id) == []
