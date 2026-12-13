from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import and_, delete, or_, select

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import (
    Friendship,
    SharedWishlistAccess,
    User,
    Wishlist,
    WishlistAccessRestriction,
)

RelationStatus = Literal["friends", "following", "follower", "none"]


@dataclass(slots=True)
class RelationsSummary:
    friends: list[User]
    following: list[User]
    followers: list[User]


async def get_relation_status(user_id: int, other_id: int) -> RelationStatus:
    """Возвращает статус связи между user_id и other_id."""
    if user_id == other_id:
        return "none"
    async with db_engine.async_session() as session:
        i_follow = (
            await session.scalar(
                select(Friendship.id).where(
                    and_(
                        Friendship.user_id == user_id,
                        Friendship.friend_id == other_id,
                    )
                )
            )
            is not None
        )
        follows_me = (
            await session.scalar(
                select(Friendship.id).where(
                    and_(
                        Friendship.user_id == other_id,
                        Friendship.friend_id == user_id,
                    )
                )
            )
            is not None
        )
    if i_follow and follows_me:
        return "friends"
    if i_follow:
        return "following"
    if follows_me:
        return "follower"
    return "none"


async def get_relations_summary(user_id: int) -> RelationsSummary:
    """Разделяет контакты пользователя на Друзей (взаимные), Подписки и Подписчиков."""
    async with db_engine.async_session() as session:
        out_res = await session.execute(
            select(Friendship.friend_id).where(Friendship.user_id == user_id)
        )
        outgoing_ids = set(out_res.scalars().all())

        in_res = await session.execute(
            select(Friendship.user_id).where(Friendship.friend_id == user_id)
        )
        incoming_ids = set(in_res.scalars().all())

        mutual_ids = outgoing_ids & incoming_ids
        following_only_ids = outgoing_ids - mutual_ids
        followers_only_ids = incoming_ids - mutual_ids

        all_ids = mutual_ids | following_only_ids | followers_only_ids
        if not all_ids:
            return RelationsSummary(friends=[], following=[], followers=[])

        users_res = await session.execute(
            select(User)
            .where(User.id.in_(all_ids))
            .order_by(User.first_name.asc(), User.id.asc())
        )
        users_by_id = {u.id: u for u in users_res.scalars().all()}

        friends = [users_by_id[uid] for uid in users_by_id if uid in mutual_ids]
        following = [
            users_by_id[uid] for uid in users_by_id if uid in following_only_ids
        ]
        followers = [
            users_by_id[uid] for uid in users_by_id if uid in followers_only_ids
        ]
        return RelationsSummary(
            friends=friends, following=following, followers=followers
        )


async def get_mutual_friends(user_id: int) -> list[User]:
    return (await get_relations_summary(user_id)).friends


async def get_following_only(user_id: int) -> list[User]:
    return (await get_relations_summary(user_id)).following


async def get_followers_only(user_id: int) -> list[User]:
    return (await get_relations_summary(user_id)).followers


async def follow_user(user_id: int, target_id: int) -> RelationStatus:
    """Подписывает user_id на target_id и возвращает итоговый статус связи."""
    if user_id == target_id:
        return "none"
    await add_friendship(user_id, target_id, mutual=False)
    return await get_relation_status(user_id, target_id)


async def unfollow_user(user_id: int, target_id: int) -> None:
    """Отписывает user_id от target_id (обратная подписка, если была, сохраняется)."""
    await remove_friendship(user_id, target_id)


async def add_mutual_friends(user_id: int, other_id: int) -> bool:
    """Создаёт взаимную дружбу (например, при переходе по инвайт-ссылке)."""
    return await add_friendship(user_id, other_id, mutual=True)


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
    return await get_mutual_friends(user_id)


async def get_shared_wishlists_of_friend(
    viewer_id: int, friend_id: int
) -> list[Wishlist]:
    """Публичные вишлисты доступны взаимным друзьям; открытые по ссылке — всем, кто их открывал (кроме ограниченных)."""
    status = await get_relation_status(viewer_id, friend_id)
    are_mutual_friends = status == "friends"

    async with db_engine.async_session() as session:
        shared_subq = select(SharedWishlistAccess.wishlist_id).where(
            SharedWishlistAccess.viewer_id == viewer_id
        )
        restricted_subq = select(WishlistAccessRestriction.wishlist_id).where(
            WishlistAccessRestriction.user_id == viewer_id
        )

        if are_mutual_friends:
            cond = and_(
                Wishlist.owner_id == friend_id,
                or_(Wishlist.is_public.is_(True), Wishlist.id.in_(shared_subq)),
                Wishlist.id.not_in(restricted_subq),
            )
        else:
            cond = and_(
                Wishlist.owner_id == friend_id,
                Wishlist.id.in_(shared_subq),
                Wishlist.id.not_in(restricted_subq),
            )

        result = await session.execute(
            select(Wishlist)
            .where(cond)
            .order_by(Wishlist.position.asc(), Wishlist.id.asc())
        )
        return list(result.scalars().all())
