from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import and_, func, select
from sqlalchemy.orm import selectinload

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import (
    Wish,
    Wishlist,
    WishlistItem,
    WishlistSection,
    WishlistSectionItem,
)
from wantwishbot.db.repositories._helpers import move_to_position, swap_positions


async def _owned_section(session, section_id: int, owner_id: int):
    return await session.scalar(
        select(WishlistSection)
        .join(Wishlist, Wishlist.id == WishlistSection.wishlist_id)
        .where(
            and_(WishlistSection.id == section_id, Wishlist.owner_id == owner_id)
        )
    )


async def create_section(
    wishlist_id: int, owner_id: int, title: str
) -> WishlistSection | None:
    async with db_engine.async_session() as session:
        wl = await session.scalar(
            select(Wishlist).where(
                and_(Wishlist.id == wishlist_id, Wishlist.owner_id == owner_id)
            )
        )
        if wl is None:
            return None
        max_pos = await session.scalar(
            select(func.coalesce(func.max(WishlistSection.position), -1)).where(
                WishlistSection.wishlist_id == wishlist_id
            )
        )
        section = WishlistSection(
            wishlist_id=wishlist_id,
            title=title,
            position=(max_pos if max_pos is not None else -1) + 1,
        )
        session.add(section)
        await session.commit()
        await session.refresh(section)
        return section


async def get_section_by_id(section_id: int) -> WishlistSection | None:
    async with db_engine.async_session() as session:
        return await session.scalar(
            select(WishlistSection).where(WishlistSection.id == section_id)
        )


async def get_section_wishes(section_id: int) -> list[Wish]:
    """Желания папки, которые всё ещё лежат в вишлисте этой папки."""
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(Wish)
            .join(WishlistSectionItem, WishlistSectionItem.wish_id == Wish.id)
            .join(
                WishlistSection,
                WishlistSection.id == WishlistSectionItem.section_id,
            )
            .join(
                WishlistItem,
                and_(
                    WishlistItem.wish_id == Wish.id,
                    WishlistItem.wishlist_id == WishlistSection.wishlist_id,
                ),
            )
            .options(selectinload(Wish.fields))
            .where(WishlistSectionItem.section_id == section_id)
            .order_by(WishlistSectionItem.position.asc(), WishlistSectionItem.id.asc())
        )
        return list(result.scalars().all())


async def get_sections_with_wishes(
    wishlist_id: int,
) -> list[tuple[WishlistSection, list[Wish]]]:
    async with db_engine.async_session() as session:
        sections = list(
            (
                await session.scalars(
                    select(WishlistSection)
                    .where(WishlistSection.wishlist_id == wishlist_id)
                    .order_by(
                        WishlistSection.position.asc(), WishlistSection.id.asc()
                    )
                )
            ).all()
        )
    return [(s, await get_section_wishes(s.id)) for s in sections]


async def _ordered_sections(session, wishlist_id: int, owner_id: int):
    wl = await session.scalar(
        select(Wishlist).where(
            and_(Wishlist.id == wishlist_id, Wishlist.owner_id == owner_id)
        )
    )
    if wl is None:
        return None
    return list(
        (
            await session.scalars(
                select(WishlistSection)
                .where(WishlistSection.wishlist_id == wishlist_id)
                .order_by(WishlistSection.position.asc(), WishlistSection.id.asc())
            )
        ).all()
    )


async def move_section(
    wishlist_id: int, owner_id: int, section_id: int, direction: str
) -> bool:
    """Сдвигает папку вишлиста вверх или вниз среди других папок."""
    async with db_engine.async_session() as session:
        sections = await _ordered_sections(session, wishlist_id, owner_id)
        if sections is None:
            return False
        idx = next((i for i, s in enumerate(sections) if s.id == section_id), -1)
        if not swap_positions(sections, idx, direction):
            return False
        await session.commit()
        return True


async def move_section_to(
    wishlist_id: int, owner_id: int, from_pos_1based: int, to_pos_1based: int
) -> bool:
    """Переносит папку с номера from на номер to (нумерация с 1)."""
    async with db_engine.async_session() as session:
        sections = await _ordered_sections(session, wishlist_id, owner_id)
        if sections is None:
            return False
        if not move_to_position(sections, from_pos_1based - 1, to_pos_1based - 1):
            return False
        await session.commit()
        return True


async def toggle_sections_at_end(wishlist_id: int, owner_id: int) -> bool | None:
    """Переключает расположение папок: сверху или в конце вишлиста."""
    async with db_engine.async_session() as session:
        wl = await session.scalar(
            select(Wishlist).where(
                and_(Wishlist.id == wishlist_id, Wishlist.owner_id == owner_id)
            )
        )
        if wl is None:
            return None
        wl.sections_at_end = not wl.sections_at_end
        await session.commit()
        return wl.sections_at_end


async def rename_section(
    section_id: int, owner_id: int, title: str
) -> WishlistSection | None:
    async with db_engine.async_session() as session:
        section = await _owned_section(session, section_id, owner_id)
        if section is None:
            return None
        section.title = title
        await session.commit()
        await session.refresh(section)
        return section


async def delete_section(section_id: int, owner_id: int) -> WishlistSection | None:
    """Удаляет только папку: желания остаются в вишлисте."""
    async with db_engine.async_session() as session:
        section = await _owned_section(session, section_id, owner_id)
        if section is None:
            return None
        await session.delete(section)
        await session.commit()
        return section


async def add_wishes_to_section(
    section_id: int, owner_id: int, wish_ids: Sequence[int]
) -> int:
    ids = list(dict.fromkeys(wish_ids))
    if not ids:
        return 0
    async with db_engine.async_session() as session:
        section = await _owned_section(session, section_id, owner_id)
        if section is None:
            return 0
        in_wishlist = set(
            (
                await session.scalars(
                    select(WishlistItem.wish_id).where(
                        and_(
                            WishlistItem.wishlist_id == section.wishlist_id,
                            WishlistItem.wish_id.in_(ids),
                        )
                    )
                )
            ).all()
        )
        existing = set(
            (
                await session.scalars(
                    select(WishlistSectionItem.wish_id).where(
                        WishlistSectionItem.section_id == section_id
                    )
                )
            ).all()
        )
        max_pos = await session.scalar(
            select(func.coalesce(func.max(WishlistSectionItem.position), -1)).where(
                WishlistSectionItem.section_id == section_id
            )
        )
        pos = (max_pos if max_pos is not None else -1) + 1
        added = 0
        for wish_id in ids:
            if wish_id not in in_wishlist or wish_id in existing:
                continue
            session.add(
                WishlistSectionItem(
                    section_id=section_id, wish_id=wish_id, position=pos
                )
            )
            pos += 1
            added += 1
        await session.commit()
        return added


async def remove_wish_from_section(
    section_id: int, owner_id: int, wish_id: int
) -> bool:
    async with db_engine.async_session() as session:
        section = await _owned_section(session, section_id, owner_id)
        if section is None:
            return False
        item = await session.scalar(
            select(WishlistSectionItem).where(
                and_(
                    WishlistSectionItem.section_id == section_id,
                    WishlistSectionItem.wish_id == wish_id,
                )
            )
        )
        if item is None:
            return False
        await session.delete(item)
        await session.commit()
        return True
