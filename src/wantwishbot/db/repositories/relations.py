from __future__ import annotations

from sqlalchemy import and_, delete, or_, select

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import (
    Friendship,
    SharedWishlistAccess,
    User,
    Wishlist,
)


async def is_friend(user_id: int, friend_id: int) -> bool:
    async with db_engine.async_session() as session:
        exists = await session.scalar(
            select(Friendship.id).where(
                and_(Friendship.user_id == user_id, Friendship.friend_id == friend_id)
            )
        )
        return exists is not None


async def add_friendship(user_id: int, friend_id: int, mutual: bool = True) -> bool:
    if user_id == friend_id:
        return False
    async with db_engine.async_session() as session:
        exists = await session.scalar(
            select(Friendship.id).where(
                and_(Friendship.user_id == user_id, Friendship.friend_id == friend_id)
            )
        )
        created = False
        if exists is None:
            session.add(Friendship(user_id=user_id, friend_id=friend_id))
            created = True
        if mutual:
            rev = await session.scalar(
                select(Friendship.id).where(
                    and_(
                        Friendship.user_id == friend_id,
                        Friendship.friend_id == user_id,
                    )
                )
            )
            if rev is None:
                session.add(Friendship(user_id=friend_id, friend_id=user_id))
        await session.commit()
        return created


async def remove_friendship(user_id: int, friend_id: int) -> None:
    async with db_engine.async_session() as session:
        await session.execute(
            delete(Friendship).where(
                and_(Friendship.user_id == user_id, Friendship.friend_id == friend_id)
            )
        )
        await session.commit()


async def get_friends(user_id: int) -> list[User]:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(User)
            .join(Friendship, Friendship.friend_id == User.id)
            .where(Friendship.user_id == user_id)
            .order_by(User.first_name.asc())
        )
        return list(result.scalars().all())


async def get_shared_wishlists_of_friend(
    viewer_id: int, friend_id: int
) -> list[Wishlist]:
    async with db_engine.async_session() as session:
        are_friends = (
            await session.scalar(
                select(Friendship.id).where(
                    or_(
                        and_(
                            Friendship.user_id == viewer_id,
                            Friendship.friend_id == friend_id,
                        ),
                        and_(
                            Friendship.user_id == friend_id,
                            Friendship.friend_id == viewer_id,
                        ),
                    )
                )
            )
            is not None
        )

        shared_subq = select(SharedWishlistAccess.wishlist_id).where(
            SharedWishlistAccess.viewer_id == viewer_id
        )

        if are_friends:
            cond = and_(
                Wishlist.owner_id == friend_id,
                or_(Wishlist.is_public.is_(True), Wishlist.id.in_(shared_subq)),
            )
        else:
            cond = and_(
                Wishlist.owner_id == friend_id,
                Wishlist.id.in_(shared_subq),
            )

        result = await session.execute(
            select(Wishlist)
            .where(cond)
            .order_by(Wishlist.position.asc(), Wishlist.id.asc())
        )
        return list(result.scalars().all())
