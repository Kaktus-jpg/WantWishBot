from __future__ import annotations

from collections.abc import Collection, Sequence

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn, _pagination_row
from wantwishbot.bot.keyboards.callbacks import MenuCD, WishlistCD
from wantwishbot.bot.keyboards.wish_folders import FolderCD
from wantwishbot.bot.misc import folder_texts as ft
from wantwishbot.bot.misc import texts
from wantwishbot.db.models import Wish

_MAX_TITLE_LEN = 40


def _short(title: str) -> str:
    if len(title) <= _MAX_TITLE_LEN:
        return title
    return title[: _MAX_TITLE_LEN - 1] + "…"


def kb_pick_existing_wishes_multi(
    wishlist_id: int,
    wishes: Sequence[Wish],
    selected_ids: Collection[int],
    total_available: int,
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []

    for idx, wish in enumerate(wishes, start=offset + 1):
        emoji_key = "selected" if wish.id in selected_ids else "unselected"
        rows.append(
            [
                _btn(
                    f"{idx}. {_short(wish.title)}",
                    WishlistCD(
                        action="toggle_pick",
                        wishlist_id=wishlist_id,
                        wish_id=wish.id,
                        page=page,
                    ).pack(),
                    emoji_key=emoji_key,
                )
            ]
        )

    bulk_row: list[InlineKeyboardButton] = []
    if len(selected_ids) < total_available:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_ALL.format(count=total_available),
                WishlistCD(
                    action="pick_all", wishlist_id=wishlist_id, page=page
                ).pack(),
                emoji_key="selected",
            )
        )
    if selected_ids:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_CLEAR,
                WishlistCD(
                    action="pick_clear", wishlist_id=wishlist_id, page=page
                ).pack(),
                emoji_key="cancel",
            )
        )
    if bulk_row:
        rows.append(bulk_row)

    rows.append(
        [
            _btn(
                ft.BTN_FOLDERS,
                FolderCD(action="list", wishlist_id=wishlist_id).pack(),
                emoji_key="list",
            )
        ]
    )

    count = len(selected_ids)
    if count:
        rows.append(
            [
                _btn(
                    texts.BTN_PICK_CONFIRM.format(count=count),
                    WishlistCD(
                        action="pick_confirm", wishlist_id=wishlist_id, page=page
                    ).pack(),
                    style="success",
                    emoji_key="add",
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_NEW_WISH,
                WishlistCD(action="new_wish", wishlist_id=wishlist_id).pack(),
                style=None if count else "success",
                emoji_key="add",
            )
        ]
    )

    rows.append(
        [
            _btn(
                texts.BTN_BACK_TO_WISHLIST,
                WishlistCD(action="view", wishlist_id=wishlist_id, page=1).pack(),
                emoji_key="back",
            ),
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            ),
        ]
    )

    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=WishlistCD(
            action="add_existing", wishlist_id=wishlist_id, page=page - 1
        ).pack(),
        next_cb=WishlistCD(
            action="add_existing", wishlist_id=wishlist_id, page=page + 1
        ).pack(),
    )
    if pag:
        rows.append(pag)

    return InlineKeyboardMarkup(inline_keyboard=rows)
