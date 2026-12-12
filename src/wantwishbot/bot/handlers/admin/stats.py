from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from wantwishbot.bot.database.requests import get_db_stats
from wantwishbot.bot.keyboards.builders import kb_admin_back
from wantwishbot.bot.keyboards.callbacks import AdminCD
from wantwishbot.bot.misc import texts
from wantwishbot.bot.utils.helpers import smart_edit_or_send

router = Router(name="admin_stats")


@router.callback_query(AdminCD.filter(F.action == "stats"))
async def cb_admin_stats(callback: CallbackQuery) -> None:
    stats = await get_db_stats()
    text = texts.ADMIN_STATS_TEXT.format(
        users=stats.users,
        wishlists=stats.wishlists,
        wishes=stats.wishes,
        fulfilled=stats.fulfilled,
        reservations=stats.reservations,
        friendships=stats.friendships,
        shared_views=stats.shared_views,
    )
    await smart_edit_or_send(callback, text, reply_markup=kb_admin_back())
    await callback.answer()
