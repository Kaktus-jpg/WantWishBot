from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import and_, func, select

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import (
    Friendship,
    SharedWishlistAccess,
    User,
    Wish,
    Wishlist,
)


@dataclass(slots=True)
class ProfileStats:
    wishlists_count: int
    wishes_count: int
    fulfilled_count: int
    friends_count: int
    reserved_count: int


@dataclass(slots=True)
class DbStats:
    users: int
    wishlists: int
    wishes: int
    fulfilled: int
    reservations: int
    friendships: int
    shared_views: int


async def upsert_user(
    tg_id: int,
    first_name: str,
    last_name: str | None = None,
    username: str | None = None,
) -> User:
    async with db_engine.async_session() as session:
        result = await session.execute(select(User).where(User.tg_id == tg_id))
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                tg_id=tg_id,
                first_name=first_name,
                last_name=last_name,
                username=username,
            )
            session.add(user)
        else:
            user.first_name = first_name
            user.last_name = last_name
            user.username = username
        await session.commit()
        await session.refresh(user)
        return user


async def get_user_by_tg_id(tg_id: int) -> User | None:
    async with db_engine.async_session() as session:
        result = await session.execute(select(User).where(User.tg_id == tg_id))
        return result.scalar_one_or_none()


async def get_user_by_id(user_id: int) -> User | None:
    async with db_engine.async_session() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()


async def get_user_by_friend_code(code: str) -> User | None:
    async with db_engine.async_session() as session:
        result = await session.execute(select(User).where(User.friend_code == code))
        return result.scalar_one_or_none()


async def get_all_user_tg_ids() -> list[int]:
    async with db_engine.async_session() as session:
        result = await session.execute(select(User.tg_id))
        return list(result.scalars().all())


async def get_profile_stats(user_id: int) -> ProfileStats:
    async with db_engine.async_session() as session:
        wl_cnt = await session.scalar(
            select(func.count(Wishlist.id)).where(Wishlist.owner_id == user_id)
        )
        w_cnt = await session.scalar(
            select(func.count(Wish.id)).where(Wish.owner_id == user_id)
        )
        f_cnt = await session.scalar(
            select(func.count(Wish.id)).where(
                and_(Wish.owner_id == user_id, Wish.is_fulfilled.is_(True))
            )
        )
        fr_cnt = await session.scalar(
            select(func.count(Friendship.id)).where(Friendship.user_id == user_id)
        )
        res_cnt = await session.scalar(
            select(func.count(Wish.id)).where(Wish.reserved_by_user_id == user_id)
        )
        return ProfileStats(
            wishlists_count=wl_cnt or 0,
            wishes_count=w_cnt or 0,
            fulfilled_count=f_cnt or 0,
            friends_count=fr_cnt or 0,
            reserved_count=res_cnt or 0,
        )


async def get_db_stats() -> DbStats:
    async with db_engine.async_session() as session:
        users = await session.scalar(select(func.count(User.id))) or 0
        wishlists = await session.scalar(select(func.count(Wishlist.id))) or 0
        wishes = await session.scalar(select(func.count(Wish.id))) or 0
        fulfilled = (
            await session.scalar(
                select(func.count(Wish.id)).where(Wish.is_fulfilled.is_(True))
            )
            or 0
        )
        reservations = (
            await session.scalar(
                select(func.count(Wish.id)).where(Wish.reserved_by_user_id.is_not(None))
            )
            or 0
        )
        friendships = await session.scalar(select(func.count(Friendship.id))) or 0
        shared_views = (
            await session.scalar(select(func.count(SharedWishlistAccess.id))) or 0
        )
        return DbStats(
            users=users,
            wishlists=wishlists,
            wishes=wishes,
            fulfilled=fulfilled,
            reservations=reservations,
            friendships=friendships,
            shared_views=shared_views,
        )
