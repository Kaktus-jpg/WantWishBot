from __future__ import annotations

import contextlib

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from wantwishbot.bot.misc import texts
from wantwishbot.db.models import Wish
from wantwishbot.services.parsers import (
    paginate,
    parse_quick_fields,
    parse_quick_wishes,
)

__all__ = [
    "format_wish_details",
    "paginate",
    "parse_quick_fields",
    "parse_quick_wishes",
    "smart_edit_or_send",
]


def format_wish_details(wish: Wish) -> str:
    if not wish.fields:
        return texts.WISH_DETAILS_NONE
    lines = [
        texts.WISH_FIELD_LINE.format(name=f.name, value=f.value)
        for f in wish.fields
    ]
    return "".join(lines)


async def smart_edit_or_send(
    target: Message | CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    photo_file_id: str | None = None,
) -> Message:
    if isinstance(target, CallbackQuery):
        msg = target.message
        if msg is None or not isinstance(msg, Message):
            raise RuntimeError("CallbackQuery has no accessible message")

        has_photo = bool(msg.photo)
        if photo_file_id:
            with contextlib.suppress(TelegramBadRequest):
                await msg.delete()
            return await msg.answer_photo(
                photo=photo_file_id,
                caption=text,
                reply_markup=reply_markup,
            )

        if has_photo:
            with contextlib.suppress(TelegramBadRequest):
                await msg.delete()
            return await msg.answer(text=text, reply_markup=reply_markup)

        try:
            edited = await msg.edit_text(text=text, reply_markup=reply_markup)
            if isinstance(edited, Message):
                return edited
            return msg
        except TelegramBadRequest as exc:
            if "message is not modified" in str(exc).lower():
                return msg
            return await msg.answer(text=text, reply_markup=reply_markup)

    if photo_file_id:
        return await target.answer_photo(
            photo=photo_file_id,
            caption=text,
            reply_markup=reply_markup,
        )
    return await target.answer(text=text, reply_markup=reply_markup)
