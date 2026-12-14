from __future__ import annotations

from collections.abc import Sequence

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn, _pagination_row
from wantwishbot.bot.keyboards.callbacks import MenuCD, WishlistCD
from wantwishbot.bot.misc import texts
from wantwishbot.db.models import Wishlist


def kb_choose_wishlist(
    wishlists: Sequence[Wishlist],
    action: str,
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    """Выбор вишлиста для команд /access, /share и /pickwishes.

    action совпадает с действием WishlistCD: access, share или add_existing.
    """
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wl in enumerate(wishlists, start=offset + 1):
        vis = texts.raw_em("public") if wl.is_public else texts.raw_em("private")
        rows.append(
            [
                _btn(
                    f"{idx}. {wl.title} {vis}",
                    WishlistCD(action=action, wishlist_id=wl.id, page=1).pack(),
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
        prev_cb=MenuCD(action=f"choose_{action}", page=page - 1).pack(),
        next_cb=MenuCD(action=f"choose_{action}", page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)
