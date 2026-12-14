from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery

from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.keyboards.share_bot import kb_share_bot
from wantwishbot.bot.misc import share_texts
from wantwishbot.bot.utils.helpers import smart_edit_or_send

router = Router(name="user_share_bot")


@router.callback_query(MenuCD.filter(F.action == "share_bot"))
async def cb_share_bot(callback: CallbackQuery, bot: Bot) -> None:
    me = await bot.get_me()
    link = f"https://t.me/{me.username}"
    await smart_edit_or_send(
        callback,
        share_texts.BOT_SHARE_TEXT.format(link=link),
        reply_markup=kb_share_bot(link),
    )
    await callback.answer()
