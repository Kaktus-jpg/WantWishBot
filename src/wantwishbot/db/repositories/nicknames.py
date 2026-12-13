from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import ContactNickname, User


def format_contact_label(user: User, nickname: str | None) -> str:
    """Форматирует имя контакта: если задан ник, показывает 'Ник (Имя Фамилия @user)'."""
    if nickname:
        if user.username:
            return f"{nickname} ({user.full_name} @{user.username})"
        return f"{nickname} ({user.full_name})"
    return user.display_label


async def get_contact_nickname(owner_id: int, target_id: int) -> str | None:
    async with db_engine.async_session() as session:
        res = await session.execute(
            select(ContactNickname.nickname).where(
                ContactNickname.owner_id == owner_id,
                ContactNickname.target_id == target_id,
            )
        )
        return res.scalar_one_or_none()


async def get_contact_nicknames_map(
    owner_id: int, target_ids: Sequence[int]
) -> dict[int, str]:
    if not target_ids:
        return {}
    async with db_engine.async_session() as session:
        res = await session.execute(
            select(ContactNickname.target_id, ContactNickname.nickname).where(
                ContactNickname.owner_id == owner_id,
                ContactNickname.target_id.in_(list(target_ids)),
            )
        )
        return {target_id: nick for target_id, nick in res.all()}


async def set_contact_nickname(
    owner_id: int, target_id: int, nickname: str
) -> str:
    clean = nickname.strip()[:64]
    async with db_engine.async_session() as session:
        res = await session.execute(
            select(ContactNickname).where(
                ContactNickname.owner_id == owner_id,
                ContactNickname.target_id == target_id,
            )
        )
        record = res.scalar_one_or_none()
        if record is None:
            record = ContactNickname(
                owner_id=owner_id, target_id=target_id, nickname=clean
            )
            session.add(record)
        else:
            record.nickname = clean
        await session.commit()
        return clean


async def delete_contact_nickname(owner_id: int, target_id: int) -> bool:
    async with db_engine.async_session() as session:
        res = await session.execute(
            select(ContactNickname).where(
                ContactNickname.owner_id == owner_id,
                ContactNickname.target_id == target_id,
            )
        )
        record = res.scalar_one_or_none()
        if record is None:
            return False
        await session.delete(record)
        await session.commit()
        return True
