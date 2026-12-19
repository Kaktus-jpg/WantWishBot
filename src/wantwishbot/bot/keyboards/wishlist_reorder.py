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


def kb_wishlist_reorder_full(
    wishlist_id: int,
    sections: Sequence[WishlistSection],
    wishes: Sequence[Wish],
    total_wishes: int,
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    """Порядок вишлиста: папки со стрелками и только желания вне папок."""
    rows: list[list[InlineKeyboardButton]] = []

    if page == 1:
        for idx, section in enumerate(sections):
            row: list[InlineKeyboardButton] = [
                _btn(
                    _short(section.title),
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

    for idx, wish in enumerate(wishes, start=offset):
        row = [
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
