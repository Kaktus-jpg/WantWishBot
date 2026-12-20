from __future__ import annotations

from sqlalchemy import and_, select

from wantwishbot.db import engine as db_engine
from wantwishbot.db.models import Wishlist


async def toggle_sections_every_page(wishlist_id: int, owner_id: int) -> bool | None:
    """Переключает: папки на каждой странице или только в начале/конце списка."""
    async with db_engine.async_session() as session:
        wl = await session.scalar(
            select(Wishlist).where(
                and_(Wishlist.id == wishlist_id, Wishlist.owner_id == owner_id)
            )
        )
        if wl is None:
            return None
        wl.sections_every_page = not wl.sections_every_page
        await session.commit()
        return wl.sections_every_page
