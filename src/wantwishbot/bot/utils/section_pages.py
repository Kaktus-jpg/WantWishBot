from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from aiogram.types import InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn
from wantwishbot.bot.keyboards.callbacks import WishlistCD
from wantwishbot.bot.utils.helpers import paginate


def split_page(
    sections: Sequence[Any],
    wishes: Sequence[Any],
    page: int,
    per_page: int,
    every_page: bool,
    at_end: bool,
) -> tuple[list[Any], list[Any], int, int, int]:
    """Разбивает папки и желания на страницы; папки входят в лимит страницы.

    Возвращает: папки страницы, желания страницы, номер страницы,
    всего страниц и смещение нумерации желаний.
    """
    if every_page:
        per = max(1, per_page - len(sections))
        page_wishes, safe_page, total_pages = paginate(list(wishes), page, per)
        return list(sections), list(page_wishes), safe_page, total_pages, (safe_page - 1) * per

    secs = [("s", s) for s in sections]
    wsh = [("w", w) for w in wishes]
    combined = wsh + secs if at_end else secs + wsh
    items, safe_page, total_pages = paginate(combined, page, per_page)
    start = (safe_page - 1) * per_page
    wish_offset = sum(1 for kind, _ in combined[:start] if kind == "w")
    page_sections = [x for kind, x in items if kind == "s"]
    page_wishes = [x for kind, x in items if kind == "w"]
    return page_sections, page_wishes, safe_page, total_pages, wish_offset


def add_sections_mode_button(
    kb: InlineKeyboardMarkup, wishlist_id: int, page: int, every_page: bool
) -> InlineKeyboardMarkup:
    """Добавляет кнопку «папки на каждой странице» под кнопкой позиции папок."""
    rows = [list(row) for row in kb.inline_keyboard]
    label = (
        "Папки на каждой странице: вкл" if every_page else "Папки на каждой странице: выкл"
    )
    row = [
        _btn(
            label,
            WishlistCD(action="sec_every", wishlist_id=wishlist_id, page=page).pack(),
            emoji_key="reorder",
        )
    ]
    idx = next(
        (
            i
            for i, r in enumerate(rows)
            if any((b.callback_data or "").startswith("wl:sec_pos:") for b in r)
        ),
        None,
    )
    if idx is None:
        rows.append(row)
    else:
        rows.insert(idx + 1, row)
    return InlineKeyboardMarkup(inline_keyboard=rows)
