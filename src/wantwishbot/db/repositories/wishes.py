from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, func, select
from sqlalchemy.orm import selectinload

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import Wish, WishField, WishlistItem
from wantwishbot.db.repositories._helpers import swap_positions


async def create_wish(
    owner_id: int,
    title: str,
    wishlist_id: int | None = None,
) -> Wish:
    async with db_engine.async_session() as session:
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
    """Создаёт желания в том порядке, в котором они указаны в сообщении (сверху вниз).

    Списки желаний сортируются по created_at по убыванию, поэтому каждому следующему
    желанию в пачке задаётся чуть более раннее время создания.
    """
    async with db_engine.async_session() as session:
        pos = 0
        if wishlist_id is not None:
            max_pos = await session.scalar(
                select(func.coalesce(func.max(WishlistItem.position), -1)).where(
                    WishlistItem.wishlist_id == wishlist_id
                )
            )
            pos = (max_pos if max_pos is not None else -1) + 1

        base_time = datetime.now(UTC)
        created: list[Wish] = []
        for idx, (title, fields) in enumerate(items):
            wish = Wish(
                owner_id=owner_id,
                title=title,
                created_at=base_time - timedelta(microseconds=idx),
            )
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
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(Wish)
            .options(selectinload(Wish.fields))
            .where(Wish.owner_id == owner_id)
            .order_by(Wish.is_fulfilled.asc(), Wish.created_at.desc(), Wish.id.asc())
        )
        return list(result.scalars().all())


async def get_wish_by_id(wish_id: int) -> Wish | None:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(Wish)
            .options(selectinload(Wish.owner), selectinload(Wish.fields))
            .where(Wish.id == wish_id)
        )
        return result.scalar_one_or_none()


async def rename_wish(
    wish_id: int, owner_id: int, new_title: str
) -> Wish | None:
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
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
        idx = next((i for i, f in enumerate(items) if f.id == field_id), -1)
        if not swap_positions(items, idx, direction):
            return False
        await session.commit()
        return True


async def delete_wish_field(field_id: int, owner_id: int) -> bool:
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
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
    async with db_engine.async_session() as session:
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
