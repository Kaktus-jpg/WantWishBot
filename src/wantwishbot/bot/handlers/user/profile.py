from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import get_profile_stats
from wantwishbot.bot.keyboards.builders import kb_profile
from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.misc import texts
from wantwishbot.bot.states.user_states import MenuState
from wantwishbot.bot.utils.helpers import smart_edit_or_send

router = Router(name="user_profile")


async def render_profile(
    target: Message | CallbackQuery, db_user: User, state: FSMContext
) -> None:
    await state.set_state(MenuState.profile)
    stats = await get_profile_stats(db_user.id)
    username = (
        f"@{html.escape(db_user.username)}"
        if db_user.username
        else texts.PROFILE_NO_USERNAME
    )
    joined = db_user.created_at.strftime("%d.%m.%Y")
    text = texts.PROFILE_TEXT.format(
        full_name=html.escape(db_user.full_name),
        username=username,
        tg_id=db_user.tg_id,
        joined_at=joined,
        wishlists_count=stats.wishlists_count,
        wishes_count=stats.wishes_count,
        fulfilled_count=stats.fulfilled_count,
        friends_count=stats.friends_count,
        reserved_count=stats.reserved_count,
    )
    await smart_edit_or_send(target, text, reply_markup=kb_profile())


@router.message(Command("profile"))
async def cmd_profile(message: Message, db_user: User, state: FSMContext) -> None:
    await render_profile(message, db_user, state)


@router.callback_query(MenuCD.filter(F.action == "profile"))
async def cb_profile(
    callback: CallbackQuery, db_user: User, state: FSMContext
) -> None:
    await render_profile(callback, db_user, state)
    await callback.answer()
