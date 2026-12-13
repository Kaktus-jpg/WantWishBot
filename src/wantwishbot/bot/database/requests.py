from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import selectinload

from wantwishbot.bot.database.engine import async_session
from wantwishbot.bot.database.models import (
    Friendship,
    SharedWishlistAccess,
    User,
    Wish,
    WishField,
    Wishlist,
    WishlistItem,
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
    async with async_session() as session:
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
    async with async_session() as session:
        result = await session.execute(select(User).where(User.tg_id == tg_id))
        return result.scalar_one_or_none()


async def get_user_by_id(user_id: int) -> User | None:
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()


async def get_user_by_friend_code(code: str) -> User | None:
    async with async_session() as session:
        result = await session.execute(select(User).where(User.friend_code == code))
        return result.scalar_one_or_none()


async def get_all_user_tg_ids() -> list[int]:
    async with async_session() as session:
        result = await session.execute(select(User.tg_id))
        return list(result.scalars().all())


async def get_profile_stats(user_id: int) -> ProfileStats:
    async with async_session() as session:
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


async def create_wishlist(owner_id: int, title: str) -> Wishlist:
    async with async_session() as session:
        max_pos = await session.scalar(
            select(func.coalesce(func.max(Wishlist.position), -1)).where(
                Wishlist.owner_id == owner_id
            )
        )
        wl = Wishlist(
            owner_id=owner_id,
            title=title,
            position=(max_pos if max_pos is not None else -1) + 1,
        )
        session.add(wl)
        await session.commit()
        await session.refresh(wl)
        return wl


async def get_user_wishlists(owner_id: int) -> list[Wishlist]:
    async with async_session() as session:
        result = await session.execute(
            select(Wishlist)
            .where(Wishlist.owner_id == owner_id)
            .order_by(Wishlist.position.asc(), Wishlist.id.asc())
        )
        return list(result.scalars().all())


async def move_user_wishlist(
    owner_id: int, wishlist_id: int, direction: str
) -> bool:
    async with async_session() as session:
        result = await session.execute(
            select(Wishlist)
            .where(Wishlist.owner_id == owner_id)
            .order_by(Wishlist.position.asc(), Wishlist.id.asc())
        )
        items = list(result.scalars().all())
        if len(items) < 2:
            return False

        for i, item in enumerate(items):
            item.position = i

        idx = next((i for i, wl in enumerate(items) if wl.id == wishlist_id), None)
        if idx is None:
            return False

        if direction == "up" and idx > 0:
            items[idx].position, items[idx - 1].position = (
                items[idx - 1].position,
                items[idx].position,
            )
        elif direction == "down" and idx < len(items) - 1:
            items[idx].position, items[idx + 1].position = (
                items[idx + 1].position,
                items[idx].position,
            )
        else:
            return False

        await session.commit()
        return True


async def rename_wishlist(
    wishlist_id: int, owner_id: int, new_title: str
) -> Wishlist | None:
    async with async_session() as session:
        result = await session.execute(
            select(Wishlist).where(
                and_(Wishlist.id == wishlist_id, Wishlist.owner_id == owner_id)
            )
        )
        wl = result.scalar_one_or_none()
        if wl is None:
            return None
        wl.title = new_title
        await session.commit()
        await session.refresh(wl)
        return wl


async def toggle_wishlist_public(wishlist_id: int, owner_id: int) -> Wishlist | None:
    async with async_session() as session:
        result = await session.execute(
            select(Wishlist).where(
                and_(Wishlist.id == wishlist_id, Wishlist.owner_id == owner_id)
            )
        )
        wl = result.scalar_one_or_none()
        if wl is None:
            return None
        wl.is_public = not wl.is_public
        await session.commit()
        await session.refresh(wl)
        return wl


async def get_wishlist_by_id(wishlist_id: int) -> Wishlist | None:
    async with async_session() as session:
        result = await session.execute(
            select(Wishlist)
            .options(selectinload(Wishlist.owner))
            .where(Wishlist.id == wishlist_id)
        )
        return result.scalar_one_or_none()


async def get_wishlist_by_token(token: str) -> Wishlist | None:
    async with async_session() as session:
        result = await session.execute(
            select(Wishlist)
            .options(selectinload(Wishlist.owner))
            .where(Wishlist.share_token == token)
        )
        return result.scalar_one_or_none()


async def delete_wishlist(wishlist_id: int, owner_id: int) -> Wishlist | None:
    async with async_session() as session:
        result = await session.execute(
            select(Wishlist).where(
                and_(Wishlist.id == wishlist_id, Wishlist.owner_id == owner_id)
            )
        )
        wl = result.scalar_one_or_none()
        if wl is None:
            return None
        await session.delete(wl)
        await session.commit()
        return wl


async def get_wishlist_wishes(wishlist_id: int) -> list[Wish]:
    async with async_session() as session:
        result = await session.execute(
            select(Wish)
            .options(selectinload(Wish.fields))
            .join(WishlistItem, WishlistItem.wish_id == Wish.id)
            .where(WishlistItem.wishlist_id == wishlist_id)
            .order_by(WishlistItem.position.asc(), WishlistItem.id.asc())
        )
        return list(result.scalars().all())


async def add_wish_to_wishlist(wishlist_id: int, wish_id: int) -> bool:
    async with async_session() as session:
        existing = await session.scalar(
            select(WishlistItem.id).where(
                and_(
                    WishlistItem.wishlist_id == wishlist_id,
                    WishlistItem.wish_id == wish_id,
                )
            )
        )
        if existing is not None:
            return False
        max_pos = await session.scalar(
            select(func.coalesce(func.max(WishlistItem.position), -1)).where(
                WishlistItem.wishlist_id == wishlist_id
            )
        )
        session.add(
            WishlistItem(
                wishlist_id=wishlist_id,
                wish_id=wish_id,
                position=(max_pos if max_pos is not None else -1) + 1,
            )
        )
        await session.commit()
        return True


async def remove_wish_from_wishlist(wishlist_id: int, wish_id: int) -> None:
    async with async_session() as session:
        await session.execute(
            delete(WishlistItem).where(
                and_(
                    WishlistItem.wishlist_id == wishlist_id,
                    WishlistItem.wish_id == wish_id,
                )
            )
        )
        await session.commit()


async def move_wishlist_item(
    wishlist_id: int, wish_id: int, direction: str
) -> bool:
    async with async_session() as session:
        result = await session.execute(
            select(WishlistItem)
            .where(WishlistItem.wishlist_id == wishlist_id)
            .order_by(WishlistItem.position.asc(), WishlistItem.id.asc())
        )
        items = list(result.scalars().all())
        if len(items) < 2:
            return False

        for i, item in enumerate(items):
            item.position = i

        idx = next((i for i, it in enumerate(items) if it.wish_id == wish_id), None)
        if idx is None:
            return False

        if direction == "up" and idx > 0:
            items[idx].position, items[idx - 1].position = (
                items[idx - 1].position,
                items[idx].position,
            )
        elif direction == "down" and idx < len(items) - 1:
            items[idx].position, items[idx + 1].position = (
                items[idx + 1].position,
                items[idx].position,
            )
        else:
            return False

        await session.commit()
        return True


async def get_wishes_not_in_wishlist(owner_id: int, wishlist_id: int) -> list[Wish]:
    async with async_session() as session:
        subq = select(WishlistItem.wish_id).where(
            WishlistItem.wishlist_id == wishlist_id
        )
        result = await session.execute(
            select(Wish)
            .where(and_(Wish.owner_id == owner_id, Wish.id.not_in(subq)))
            .order_by(Wish.created_at.desc())
        )
        return list(result.scalars().all())


async def create_wish(
    owner_id: int,
    title: str,
    wishlist_id: int | None = None,
) -> Wish:
    async with async_session() as session:
        wish = Wish(owner_id=owner_id, title=title)
        session.add(wish)
        await session.flush()
        if wishlist_id is not None:
            max_pos = await session.scalar(
                select(func.coalesce(func.max(WishlistItem.position), -1)).where(
                    WishlistItem.wishlist_id == wishlist_id
                )
            )
            session.add(
                WishlistItem(
                    wishlist_id=wishlist_id,
                    wish_id=wish.id,
                    position=(max_pos if max_pos is not None else -1) + 1,
                )
            )
        await session.commit()
        await session.refresh(wish)
        return wish


async def create_wishes_bulk(
    owner_id: int,
    items: list[tuple[str, list[tuple[str, str]]]],
    wishlist_id: int | None = None,
) -> list[Wish]:
    async with async_session() as session:
        pos = 0
        if wishlist_id is not None:
            max_pos = await session.scalar(
                select(func.coalesce(func.max(WishlistItem.position), -1)).where(
                    WishlistItem.wishlist_id == wishlist_id
                )
            )
            pos = (max_pos if max_pos is not None else -1) + 1

        created: list[Wish] = []
        for title, fields in items:
            wish = Wish(owner_id=owner_id, title=title)
            session.add(wish)
            await session.flush()
            for f_idx, (fname, fval) in enumerate(fields):
                session.add(
                    WishField(
                        wish_id=wish.id, name=fname, value=fval, position=f_idx
                    )
                )
            if wishlist_id is not None:
                session.add(
                    WishlistItem(
                        wishlist_id=wishlist_id, wish_id=wish.id, position=pos
                    )
                )
                pos += 1
            created.append(wish)

        await session.commit()
        return created


async def get_user_wishes(owner_id: int) -> list[Wish]:
    async with async_session() as session:
        result = await session.execute(
            select(Wish)
            .options(selectinload(Wish.fields))
            .where(Wish.owner_id == owner_id)
            .order_by(Wish.is_fulfilled.asc(), Wish.created_at.desc())
        )
        return list(result.scalars().all())


async def get_wish_by_id(wish_id: int) -> Wish | None:
    async with async_session() as session:
        result = await session.execute(
            select(Wish)
            .options(selectinload(Wish.owner), selectinload(Wish.fields))
            .where(Wish.id == wish_id)
        )
        return result.scalar_one_or_none()


async def rename_wish(
    wish_id: int, owner_id: int, new_title: str
) -> Wish | None:
    async with async_session() as session:
        result = await session.execute(
            select(Wish).where(and_(Wish.id == wish_id, Wish.owner_id == owner_id))
        )
        wish = result.scalar_one_or_none()
        if wish is None:
            return None
        wish.title = new_title
        await session.commit()
        await session.refresh(wish)
        return wish


async def update_wish_photo(
    wish_id: int, owner_id: int, photo_file_id: str | None
) -> Wish | None:
    async with async_session() as session:
        result = await session.execute(
            select(Wish).where(and_(Wish.id == wish_id, Wish.owner_id == owner_id))
        )
        wish = result.scalar_one_or_none()
        if wish is None:
            return None
        wish.photo_file_id = photo_file_id
        await session.commit()
        await session.refresh(wish)
        return wish


async def add_wish_field(
    wish_id: int, owner_id: int, name: str, value: str
) -> WishField | None:
    async with async_session() as session:
        wish = await session.scalar(
            select(Wish).where(and_(Wish.id == wish_id, Wish.owner_id == owner_id))
        )
        if wish is None:
            return None
        max_pos = await session.scalar(
            select(func.coalesce(func.max(WishField.position), -1)).where(
                WishField.wish_id == wish_id
            )
        )
        field = WishField(
            wish_id=wish_id,
            name=name,
            value=value,
            position=(max_pos if max_pos is not None else -1) + 1,
        )
        session.add(field)
        await session.commit()
        await session.refresh(field)
        return field


async def add_wish_fields_bulk(
    wish_id: int, owner_id: int, fields: list[tuple[str, str]]
) -> int:
    async with async_session() as session:
        wish = await session.scalar(
            select(Wish).where(and_(Wish.id == wish_id, Wish.owner_id == owner_id))
        )
        if wish is None:
            return 0
        max_pos = await session.scalar(
            select(func.coalesce(func.max(WishField.position), -1)).where(
                WishField.wish_id == wish_id
            )
        )
        pos = (max_pos if max_pos is not None else -1) + 1
        for name, value in fields:
            session.add(
                WishField(wish_id=wish_id, name=name, value=value, position=pos)
            )
            pos += 1
        await session.commit()
        return len(fields)


async def move_wish_field(
    wish_id: int, owner_id: int, field_id: int, direction: str
) -> bool:
    async with async_session() as session:
        wish = await session.scalar(
            select(Wish).where(and_(Wish.id == wish_id, Wish.owner_id == owner_id))
        )
        if wish is None:
            return False
        result = await session.execute(
            select(WishField)
            .where(WishField.wish_id == wish_id)
            .order_by(WishField.position.asc(), WishField.id.asc())
        )
        items = list(result.scalars().all())
        if len(items) < 2:
            return False

        for i, item in enumerate(items):
            item.position = i

        idx = next((i for i, f in enumerate(items) if f.id == field_id), None)
        if idx is None:
            return False

        if direction == "up" and idx > 0:
            items[idx].position, items[idx - 1].position = (
                items[idx - 1].position,
                items[idx].position,
            )
        elif direction == "down" and idx < len(items) - 1:
            items[idx].position, items[idx + 1].position = (
                items[idx + 1].position,
                items[idx].position,
            )
        else:
            return False

        await session.commit()
        return True


async def delete_wish_field(field_id: int, owner_id: int) -> bool:
    async with async_session() as session:
        result = await session.execute(
            select(WishField)
            .join(Wish, Wish.id == WishField.wish_id)
            .where(and_(WishField.id == field_id, Wish.owner_id == owner_id))
        )
        field = result.scalar_one_or_none()
        if field is None:
            return False
        await session.delete(field)
        await session.commit()
        return True


async def toggle_wish_fulfilled(wish_id: int, owner_id: int) -> Wish | None:
    async with async_session() as session:
        result = await session.execute(
            select(Wish).where(and_(Wish.id == wish_id, Wish.owner_id == owner_id))
        )
        wish = result.scalar_one_or_none()
        if wish is None:
            return None
        wish.is_fulfilled = not wish.is_fulfilled
        await session.commit()
        await session.refresh(wish)
        return wish


async def delete_wish(wish_id: int, owner_id: int) -> Wish | None:
    async with async_session() as session:
        result = await session.execute(
            select(Wish).where(and_(Wish.id == wish_id, Wish.owner_id == owner_id))
        )
        wish = result.scalar_one_or_none()
        if wish is None:
            return None
        await session.delete(wish)
        await session.commit()
        return wish


async def reserve_wish(wish_id: int, user_id: int) -> str:
    async with async_session() as session:
        result = await session.execute(select(Wish).where(Wish.id == wish_id))
        wish = result.scalar_one_or_none()
        if wish is None:
            return "not_found"
        if wish.owner_id == user_id:
            return "own"
        if wish.reserved_by_user_id is None:
            wish.reserved_by_user_id = user_id
            await session.commit()
            return "reserved"
        if wish.reserved_by_user_id == user_id:
            wish.reserved_by_user_id = None
            await session.commit()
            return "unreserved"
        return "already_reserved"


async def record_shared_access(viewer_id: int, wishlist_id: int) -> None:
    async with async_session() as session:
        exists = await session.scalar(
            select(SharedWishlistAccess.id).where(
                and_(
                    SharedWishlistAccess.viewer_id == viewer_id,
                    SharedWishlistAccess.wishlist_id == wishlist_id,
                )
            )
        )
        if exists is None:
            session.add(
                SharedWishlistAccess(viewer_id=viewer_id, wishlist_id=wishlist_id)
            )
            await session.commit()


async def is_friend(user_id: int, friend_id: int) -> bool:
    async with async_session() as session:
        exists = await session.scalar(
            select(Friendship.id).where(
                and_(Friendship.user_id == user_id, Friendship.friend_id == friend_id)
            )
        )
        return exists is not None


async def add_friendship(user_id: int, friend_id: int, mutual: bool = True) -> bool:
    if user_id == friend_id:
        return False
    async with async_session() as session:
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
    async with async_session() as session:
        await session.execute(
            delete(Friendship).where(
                and_(Friendship.user_id == user_id, Friendship.friend_id == friend_id)
            )
        )
        await session.commit()


async def get_friends(user_id: int) -> list[User]:
    async with async_session() as session:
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
    async with async_session() as session:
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


async def get_db_stats() -> DbStats:
    async with async_session() as session:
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
