from __future__ import annotations

from sqlalchemy import and_, delete, func, select
from sqlalchemy.orm import selectinload

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import (
    SharedWishlistAccess,
    Wish,
    Wishlist,
    WishlistItem,
    WishlistSection,
    WishlistSectionItem,
)
from wantwishbot.db.repositories._helpers import (
    apply_on_subset,
    move_to_position,
    swap_positions,
)


async def create_wishlist(owner_id: int, title: str, is_public: bool = True) -> Wishlist:
    async with db_engine.async_session() as session:
        max_pos = await session.scalar(
            select(func.coalesce(func.max(Wishlist.position), -1)).where(
                Wishlist.owner_id == owner_id
            )
        )
        wl = Wishlist(
            owner_id=owner_id,
            title=title,
            is_public=is_public,
            position=(max_pos if max_pos is not None else -1) + 1,
        )
        session.add(wl)
        await session.commit()
        await session.refresh(wl)
        return wl


async def get_user_wishlists(owner_id: int) -> list[Wishlist]:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(Wishlist)
            .where(Wishlist.owner_id == owner_id)
            .order_by(Wishlist.position.asc(), Wishlist.id.asc())
        )
        return list(result.scalars().all())


async def move_user_wishlist(
    owner_id: int, wishlist_id: int, direction: str
) -> bool:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(Wishlist)
            .where(Wishlist.owner_id == owner_id)
            .order_by(Wishlist.position.asc(), Wishlist.id.asc())
        )
        items = list(result.scalars().all())
        idx = next((i for i, wl in enumerate(items) if wl.id == wishlist_id), -1)
        if not swap_positions(items, idx, direction):
            return False
        await session.commit()
        return True


async def move_user_wishlist_to(
    owner_id: int, from_pos_1based: int, to_pos_1based: int
) -> bool:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(Wishlist)
            .where(Wishlist.owner_id == owner_id)
            .order_by(Wishlist.position.asc(), Wishlist.id.asc())
        )
        items = list(result.scalars().all())
        if not move_to_position(items, from_pos_1based - 1, to_pos_1based - 1):
            return False
        await session.commit()
        return True


async def rename_wishlist(
    wishlist_id: int, owner_id: int, new_title: str
) -> Wishlist | None:
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(Wishlist)
            .options(selectinload(Wishlist.owner))
            .where(Wishlist.id == wishlist_id)
        )
        return result.scalar_one_or_none()


async def get_wishlist_by_token(token: str) -> Wishlist | None:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(Wishlist)
            .options(selectinload(Wishlist.owner))
            .where(Wishlist.share_token == token)
        )
        return result.scalar_one_or_none()


async def delete_wishlist(wishlist_id: int, owner_id: int) -> Wishlist | None:
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(Wish)
            .options(selectinload(Wish.fields))
            .join(WishlistItem, WishlistItem.wish_id == Wish.id)
            .where(WishlistItem.wishlist_id == wishlist_id)
            .order_by(WishlistItem.position.asc(), WishlistItem.id.asc())
        )
        return list(result.scalars().all())


async def add_wish_to_wishlist(wishlist_id: int, wish_id: int) -> bool:
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
        await session.execute(
            delete(WishlistItem).where(
                and_(
                    WishlistItem.wishlist_id == wishlist_id,
                    WishlistItem.wish_id == wish_id,
                )
            )
        )
        await session.commit()


async def _section_wish_ids(session, wishlist_id: int) -> set[int]:
    """Желания вишлиста, которые лежат в его папках и не видны в общем списке."""
    rows = await session.scalars(
        select(WishlistSectionItem.wish_id)
        .join(
            WishlistSection,
            WishlistSection.id == WishlistSectionItem.section_id,
        )
        .where(WishlistSection.wishlist_id == wishlist_id)
    )
    return set(rows.all())


async def move_wishlist_item(
    wishlist_id: int, wish_id: int, direction: str
) -> bool:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(WishlistItem)
            .where(WishlistItem.wishlist_id == wishlist_id)
            .order_by(WishlistItem.position.asc(), WishlistItem.id.asc())
        )
        items = list(result.scalars().all())
        hidden = await _section_wish_ids(session, wishlist_id)
        visible = [it for it in items if it.wish_id not in hidden]
        idx = next((i for i, it in enumerate(visible) if it.wish_id == wish_id), -1)
        moved = apply_on_subset(
            items,
            lambda it: it.wish_id not in hidden,
            lambda sub: swap_positions(sub, idx, direction),
        )
        if not moved:
            return False
        await session.commit()
        return True


async def move_wishlist_item_to(
    wishlist_id: int, from_pos_1based: int, to_pos_1based: int
) -> bool:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(WishlistItem)
            .where(WishlistItem.wishlist_id == wishlist_id)
            .order_by(WishlistItem.position.asc(), WishlistItem.id.asc())
        )
        items = list(result.scalars().all())
        hidden = await _section_wish_ids(session, wishlist_id)
        moved = apply_on_subset(
            items,
            lambda it: it.wish_id not in hidden,
            lambda sub: move_to_position(
                sub, from_pos_1based - 1, to_pos_1based - 1
            ),
        )
        if not moved:
            return False
        await session.commit()
        return True


async def get_wishes_not_in_wishlist(owner_id: int, wishlist_id: int) -> list[Wish]:
    async with db_engine.async_session() as session:
        subq = select(WishlistItem.wish_id).where(
            WishlistItem.wishlist_id == wishlist_id
        )
        result = await session.execute(
            select(Wish)
            .where(and_(Wish.owner_id == owner_id, Wish.id.not_in(subq)))
            .order_by(Wish.created_at.desc())
        )
        return list(result.scalars().all())


async def record_shared_access(viewer_id: int, wishlist_id: int) -> None:
    async with db_engine.async_session() as session:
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
