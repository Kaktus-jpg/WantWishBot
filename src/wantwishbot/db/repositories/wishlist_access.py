from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import and_, select

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import (
    SharedWishlistAccess,
    User,
    Wishlist,
    WishlistAccessRestriction,
)
from wantwishbot.db.repositories.relations import get_mutual_friends

AccessSource = Literal["friend", "link", "both"]


@dataclass(slots=True)
class WishlistViewerEntry:
    user: User
    source: AccessSource
    is_restricted: bool


async def is_user_restricted_from_wishlist(
    wishlist_id: int, user_id: int
) -> bool:
    async with db_engine.async_session() as session:
        exists = await session.scalar(
            select(WishlistAccessRestriction.id).where(
                and_(
                    WishlistAccessRestriction.wishlist_id == wishlist_id,
                    WishlistAccessRestriction.user_id == user_id,
                )
            )
        )
        return exists is not None


async def restrict_user_from_wishlist(
    wishlist_id: int, user_id: int
) -> bool:
    async with db_engine.async_session() as session:
        exists = await session.scalar(
            select(WishlistAccessRestriction.id).where(
                and_(
                    WishlistAccessRestriction.wishlist_id == wishlist_id,
                    WishlistAccessRestriction.user_id == user_id,
                )
            )
        )
        if exists is not None:
            return False
        session.add(
            WishlistAccessRestriction(wishlist_id=wishlist_id, user_id=user_id)
        )
        await session.commit()
        return True


async def unrestrict_user_from_wishlist(
    wishlist_id: int, user_id: int
) -> bool:
    async with db_engine.async_session() as session:
        res = await session.execute(
            select(WishlistAccessRestriction).where(
                and_(
                    WishlistAccessRestriction.wishlist_id == wishlist_id,
                    WishlistAccessRestriction.user_id == user_id,
                )
            )
        )
        record = res.scalar_one_or_none()
        if record is None:
            return False
        await session.delete(record)
        await session.commit()
        return True


async def toggle_wishlist_user_restriction(
    wishlist_id: int, user_id: int
) -> bool:
    """Переключает ограничение доступа. Возвращает True, если доступ теперь ограничен."""
    if await is_user_restricted_from_wishlist(wishlist_id, user_id):
        await unrestrict_user_from_wishlist(wishlist_id, user_id)
        return False
    await restrict_user_from_wishlist(wishlist_id, user_id)
    return True


async def get_wishlist_viewers(
    wishlist_id: int, owner_id: int
) -> list[WishlistViewerEntry]:
    """Возвращает всех пользователей с доступом к вишлисту (друзья и/или по ссылке) и их статус ограничения."""
    async with db_engine.async_session() as session:
        wl = await session.get(Wishlist, wishlist_id)
        if wl is None or wl.owner_id != owner_id:
            return []

        link_res = await session.execute(
            select(SharedWishlistAccess.viewer_id).where(
                SharedWishlistAccess.wishlist_id == wishlist_id
            )
        )
        link_ids = set(link_res.scalars().all())

        restr_res = await session.execute(
            select(WishlistAccessRestriction.user_id).where(
                WishlistAccessRestriction.wishlist_id == wishlist_id
            )
        )
        restricted_ids = set(restr_res.scalars().all())

    friend_ids: set[int] = set()
    if wl.is_public:
        friends = await get_mutual_friends(owner_id)
        friend_ids = {u.id for u in friends}

    all_ids = (friend_ids | link_ids | restricted_ids) - {owner_id}
    if not all_ids:
        return []

    async with db_engine.async_session() as session:
        users_res = await session.execute(
            select(User)
            .where(User.id.in_(all_ids))
            .order_by(User.first_name.asc(), User.id.asc())
        )
        users = list(users_res.scalars().all())

    entries: list[WishlistViewerEntry] = []
    for u in users:
        in_friends = u.id in friend_ids
        in_links = u.id in link_ids
        if in_friends and in_links:
            source: AccessSource = "both"
        elif in_friends:
            source = "friend"
        else:
            source = "link"
        entries.append(
            WishlistViewerEntry(
                user=u,
                source=source,
                is_restricted=u.id in restricted_ids,
            )
        )
    return entries
