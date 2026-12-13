from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.requests import get_db_stats
from wantwishbot.bot.keyboards.builders import kb_admin_back
from wantwishbot.bot.keyboards.callbacks import AdminCD
from wantwishbot.bot.misc import texts
from wantwishbot.bot.utils.helpers import smart_edit_or_send

router = Router(name="admin_stats")


async def render_admin_stats(target: Message | CallbackQuery) -> None:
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
    await smart_edit_or_send(target, text, reply_markup=kb_admin_back())


@router.message(Command("stats"))
async def cmd_admin_stats(message: Message) -> None:
    await render_admin_stats(message)


@router.callback_query(AdminCD.filter(F.action == "stats"))
async def cb_admin_stats(callback: CallbackQuery) -> None:
    await render_admin_stats(callback)
    await callback.answer()
