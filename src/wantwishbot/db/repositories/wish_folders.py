from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import and_, func, select
from sqlalchemy.orm import selectinload

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import Wish, WishField, WishFolder, WishFolderItem


async def create_folder(owner_id: int, title: str) -> WishFolder:
    async with db_engine.async_session() as session:
        max_pos = await session.scalar(
            select(func.coalesce(func.max(WishFolder.position), -1)).where(
                WishFolder.owner_id == owner_id
            )
        )
        folder = WishFolder(
            owner_id=owner_id,
            title=title,
            position=(max_pos if max_pos is not None else -1) + 1,
        )
        session.add(folder)
        await session.commit()
        await session.refresh(folder)
        return folder


async def get_user_folders(owner_id: int) -> list[WishFolder]:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(WishFolder)
            .options(selectinload(WishFolder.items))
            .where(WishFolder.owner_id == owner_id)
            .order_by(WishFolder.position.asc(), WishFolder.id.asc())
        )
        return list(result.scalars().all())


async def get_folder_by_id(folder_id: int) -> WishFolder | None:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(WishFolder)
            .options(selectinload(WishFolder.items))
            .where(WishFolder.id == folder_id)
        )
        return result.scalar_one_or_none()


async def get_folder_wishes(folder_id: int) -> list[Wish]:
    async with db_engine.async_session() as session:
        result = await session.execute(
            select(Wish)
            .join(WishFolderItem, WishFolderItem.wish_id == Wish.id)
            .options(selectinload(Wish.fields))
            .where(WishFolderItem.folder_id == folder_id)
            .order_by(WishFolderItem.position.asc(), WishFolderItem.id.asc())
        )
        return list(result.scalars().all())


async def rename_folder(
    folder_id: int, owner_id: int, new_title: str
) -> WishFolder | None:
    async with db_engine.async_session() as session:
        folder = await session.scalar(
            select(WishFolder).where(
                and_(WishFolder.id == folder_id, WishFolder.owner_id == owner_id)
            )
        )
        if folder is None:
            return None
        folder.title = new_title
        await session.commit()
        await session.refresh(folder)
        return folder


async def delete_folder(folder_id: int, owner_id: int) -> WishFolder | None:
    """Удаляет только папку: сами желания остаются."""
    async with db_engine.async_session() as session:
        folder = await session.scalar(
            select(WishFolder).where(
                and_(WishFolder.id == folder_id, WishFolder.owner_id == owner_id)
            )
        )
        if folder is None:
            return None
        await session.delete(folder)
        await session.commit()
        return folder


async def add_wishes_to_folder(
    folder_id: int, owner_id: int, wish_ids: Sequence[int]
) -> int:
    """Добавляет желания владельца в папку (дубликаты пропускаются)."""
    ids = list(dict.fromkeys(wish_ids))
    if not ids:
        return 0
    async with db_engine.async_session() as session:
        folder = await session.scalar(
            select(WishFolder).where(
                and_(WishFolder.id == folder_id, WishFolder.owner_id == owner_id)
            )
        )
        if folder is None:
            return 0
        owned = set(
            (
                await session.scalars(
                    select(Wish.id).where(
                        and_(Wish.owner_id == owner_id, Wish.id.in_(ids))
                    )
                )
            ).all()
        )
        existing = set(
            (
                await session.scalars(
                    select(WishFolderItem.wish_id).where(
                        WishFolderItem.folder_id == folder_id
                    )
                )
            ).all()
        )
        max_pos = await session.scalar(
            select(func.coalesce(func.max(WishFolderItem.position), -1)).where(
                WishFolderItem.folder_id == folder_id
            )
        )
        pos = (max_pos if max_pos is not None else -1) + 1
        added = 0
        for wish_id in ids:
            if wish_id not in owned or wish_id in existing:
                continue
            session.add(
                WishFolderItem(folder_id=folder_id, wish_id=wish_id, position=pos)
            )
            pos += 1
            added += 1
        await session.commit()
        return added


async def remove_wish_from_folder(
    folder_id: int, owner_id: int, wish_id: int
) -> bool:
    async with db_engine.async_session() as session:
        item = await session.scalar(
            select(WishFolderItem)
            .join(WishFolder, WishFolder.id == WishFolderItem.folder_id)
            .where(
                and_(
                    WishFolderItem.folder_id == folder_id,
                    WishFolderItem.wish_id == wish_id,
                    WishFolder.owner_id == owner_id,
                )
            )
        )
        if item is None:
            return False
        await session.delete(item)
        await session.commit()
        return True


async def add_fields_to_wishes(
    owner_id: int, wish_ids: Sequence[int], fields: Sequence[tuple[str, str]]
) -> int:
    """Добавляет одни и те же характеристики сразу нескольким желаниям.

    Возвращает количество желаний, к которым добавлены характеристики.
    """
    ids = list(dict.fromkeys(wish_ids))
    if not ids or not fields:
        return 0
    async with db_engine.async_session() as session:
        owned_ids = list(
            (
                await session.scalars(
                    select(Wish.id).where(
                        and_(Wish.owner_id == owner_id, Wish.id.in_(ids))
                    )
                )
            ).all()
        )
        for wish_id in owned_ids:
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
        return len(owned_ids)
