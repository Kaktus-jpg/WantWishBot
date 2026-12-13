from __future__ import annotations

import math
import re
from typing import TypeVar

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from wantwishbot.bot.database.models import Wish
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE

T = TypeVar("T")

_FIELD_LINE_RE = re.compile(r"^\s*(.+?)\s*(?:—|–|-|:)\s+(.+?)\s*$")


def parse_quick_fields(html_text: str) -> list[tuple[str, str]]:
    """
    Парсит строки вида 'Поле - Значение' или 'Поле: Значение'.
    Работает с message.html_text, чтобы сохранять ссылки <a href="...">тык</a>.
    """
    parsed: list[tuple[str, str]] = []
    for line in html_text.splitlines():
        line = line.strip()
        if not line:
            continue
        match = _FIELD_LINE_RE.match(line)
        if not match:
            return []
        name = match.group(1).strip()[:100]
        value = match.group(2).strip()[:1000]
        if not name or not value:
            return []
        parsed.append((name, value))
    return parsed


def paginate(
    items: list[T], page: int, per_page: int = ITEMS_PER_PAGE
) -> tuple[list[T], int, int]:
    """Возвращает (срез_элементов, текущая_страница, всего_страниц)."""
    total_pages = max(1, math.ceil(len(items) / per_page))
    safe_page = max(1, min(page, total_pages))
    start = (safe_page - 1) * per_page
    end = start + per_page
    return items[start:end], safe_page, total_pages


def format_wish_details(wish: Wish) -> str:
    if not wish.fields:
        return texts.WISH_DETAILS_NONE
    lines = [
        texts.WISH_FIELD_LINE.format(
            name=f.name,
            value=f.value,
        )
        for f in wish.fields
    ]
    return "".join(lines)


async def smart_edit_or_send(
    target: Message | CallbackQuery,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    photo_file_id: str | None = None,
) -> Message:
    """
    Аккуратно обновляет сообщение при переходе по Inline-кнопкам.
    Если нужно показать фото или текущее сообщение было с фото — удаляет старое и отправляет новое.
    """
    if isinstance(target, CallbackQuery):
        msg = target.message
        if msg is None or not isinstance(msg, Message):
            raise RuntimeError("CallbackQuery has no accessible message")

        has_photo = bool(msg.photo)
        if photo_file_id:
            try:
                await msg.delete()
            except TelegramBadRequest:
                pass
            return await msg.answer_photo(
                photo=photo_file_id,
                caption=text,
                reply_markup=reply_markup,
            )

        if has_photo:
            try:
                await msg.delete()
            except TelegramBadRequest:
                pass
            return await msg.answer(text=text, reply_markup=reply_markup)

        try:
            edited = await msg.edit_text(text=text, reply_markup=reply_markup)
            if isinstance(edited, Message):
                return edited
            return msg
        except TelegramBadRequest:
            return await msg.answer(text=text, reply_markup=reply_markup)

    if photo_file_id:
        return await target.answer_photo(
            photo=photo_file_id,
            caption=text,
            reply_markup=reply_markup,
        )
    return await target.answer(text=text, reply_markup=reply_markup)
