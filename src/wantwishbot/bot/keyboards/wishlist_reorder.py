from __future__ import annotations

from collections.abc import Sequence

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn, _pagination_row
from wantwishbot.bot.keyboards.callbacks import MenuCD, WishlistCD
from wantwishbot.bot.misc import texts
from wantwishbot.db.models import Wish, WishlistSection

_MAX_TITLE_LEN = 40


def _short(title: str) -> str:
    if len(title) <= _MAX_TITLE_LEN:
        return title
    return title[: _MAX_TITLE_LEN - 1] + "…"


def _section_rows(
    wishlist_id: int, sections: Sequence[WishlistSection], page: int
) -> list[list[InlineKeyboardButton]]:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, section in enumerate(sections):
        row: list[InlineKeyboardButton] = [
            _btn(
                f"п{idx + 1}. {_short(section.title)}",
                MenuCD(action="noop").pack(),
                emoji_key="group",
            )
        ]
        if idx > 0:
            row.append(
                _btn(
                    "",
                    WishlistCD(
                        action="sec_up",
                        wishlist_id=wishlist_id,
                        wish_id=section.id,
                        page=page,
                    ).pack(),
                    emoji_key="up",
                )
            )
        if idx < len(sections) - 1:
            row.append(
                _btn(
                    "",
                    WishlistCD(
                        action="sec_down",
                        wishlist_id=wishlist_id,
                        wish_id=section.id,
                        page=page,
                    ).pack(),
                    emoji_key="down",
                )
            )
        rows.append(row)
    return rows


def _wish_rows(
    wishlist_id: int,
    wishes: Sequence[Wish],
    total_wishes: int,
    page: int,
    offset: int,
) -> list[list[InlineKeyboardButton]]:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wish in enumerate(wishes, start=offset):
        row: list[InlineKeyboardButton] = [
            _btn(
                f"{idx + 1}. {wish.title}",
                MenuCD(action="noop").pack(),
            )
        ]
        if idx > 0:
            row.append(
                _btn(
                    "",
                    WishlistCD(
                        action="move_up",
                        wishlist_id=wishlist_id,
                        wish_id=wish.id,
                        page=page,
                    ).pack(),
                    emoji_key="up",
                )
            )
        if idx < total_wishes - 1:
            row.append(
                _btn(
                    "",
                    WishlistCD(
                        action="move_down",
                        wishlist_id=wishlist_id,
                        wish_id=wish.id,
                        page=page,
                    ).pack(),
                    emoji_key="down",
                )
            )
        rows.append(row)
    return rows


def kb_wishlist_reorder_full(
    wishlist_id: int,
    sections: Sequence[WishlistSection],
    wishes: Sequence[Wish],
    total_wishes: int,
    page: int,
    total_pages: int,
    offset: int,
    sections_at_end: bool = False,
) -> InlineKeyboardMarkup:
    """Порядок вишлиста: папки и только желания вне папок.

    Папки показываются там же, где и в обычном виде вишлиста: сверху на первой
    странице или снизу на последней, если включено «папки в конце».
    """
    rows: list[list[InlineKeyboardButton]] = []
    show_sections = (page == total_pages) if sections_at_end else (page == 1)
    section_rows = _section_rows(wishlist_id, sections, page) if show_sections else []
    wish_rows = _wish_rows(wishlist_id, wishes, total_wishes, page, offset)

    if sections_at_end:
        rows.extend(wish_rows)
        rows.extend(section_rows)
    else:
        rows.extend(section_rows)
        rows.extend(wish_rows)

    if sections:
        rows.append(
            [
                _btn(
                    "Папки: в начало" if sections_at_end else "Папки: в конец",
                    WishlistCD(
                        action="sec_pos", wishlist_id=wishlist_id, page=page
                    ).pack(),
                    emoji_key="reorder",
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_DONE_REORDER,
                WishlistCD(
                    action="view", wishlist_id=wishlist_id, page=page
                ).pack(),
                style="success",
                emoji_key="done",
            )
        ]
    )
    rows.append(
        [
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            )
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=WishlistCD(
            action="reorder", wishlist_id=wishlist_id, page=page - 1
        ).pack(),
        next_cb=WishlistCD(
            action="reorder", wishlist_id=wishlist_id, page=page + 1
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)
