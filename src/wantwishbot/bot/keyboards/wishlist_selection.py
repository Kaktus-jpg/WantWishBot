from __future__ import annotations

from collections.abc import Collection, Sequence

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn, _pagination_row
from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.misc import texts
from wantwishbot.db.models import Wishlist

_MAX_TITLE_LEN = 40


class WlSelCD(CallbackData, prefix="wlsel"):
    action: str
    wishlist_id: int = 0
    fmt: str = ""
    page: int = 1


def _short(title: str) -> str:
    if len(title) <= _MAX_TITLE_LEN:
        return title
    return title[: _MAX_TITLE_LEN - 1] + "…"


def add_select_button_to_wishlists(
    kb: InlineKeyboardMarkup, page: int = 1
) -> InlineKeyboardMarkup:
    rows = [list(row) for row in kb.inline_keyboard]
    sel_row = [
        _btn(
            "Выбрать",
            WlSelCD(action="open", page=page).pack(),
            emoji_key="selected",
        )
    ]
    anchor = next(
        (
            i
            for i, row in enumerate(rows)
            if any((b.callback_data or "").startswith("wlio:") for b in row)
        ),
        None,
    )
    if anchor is None:
        main_cb = MenuCD(action="main").pack()
        anchor = next(
            (
                i
                for i, row in enumerate(rows)
                if any(b.callback_data == main_cb for b in row)
            ),
            None,
        )
    if anchor is None:
        rows.append(sel_row)
    else:
        rows.insert(anchor, sel_row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_wishlists_select(
    wishlists: Sequence[Wishlist],
    selected_ids: Collection[int],
    total: int,
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wl in enumerate(wishlists, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {_short(wl.title)}",
                    WlSelCD(
                        action="tg", wishlist_id=wl.id, page=page
                    ).pack(),
                    emoji_key="selected" if wl.id in selected_ids else "unselected",
                )
            ]
        )

    bulk_row: list[InlineKeyboardButton] = []
    if len(selected_ids) < total:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_ALL.format(count=total),
                WlSelCD(action="all", page=page).pack(),
                emoji_key="selected",
            )
        )
    if selected_ids:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_CLEAR,
                WlSelCD(action="clear", page=page).pack(),
                emoji_key="cancel",
            )
        )
    if bulk_row:
        rows.append(bulk_row)

    count = len(selected_ids)
    if count:
        rows.append(
            [
                _btn(
                    f"Экспортировать ({count})",
                    WlSelCD(action="exp", page=page).pack(),
                    emoji_key="share",
                )
            ]
        )
        rows.append(
            [
                _btn(
                    "Сделать публичными",
                    WlSelCD(action="pub", page=page).pack(),
                    emoji_key="public",
                ),
                _btn(
                    "Сделать приватными",
                    WlSelCD(action="priv", page=page).pack(),
                    emoji_key="private",
                ),
            ]
        )
        rows.append(
            [
                _btn(
                    f"Удалить ({count})",
                    WlSelCD(action="del", page=page).pack(),
                    style="danger",
                    emoji_key="delete",
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_BACK,
                MenuCD(action="wishlists", page=1).pack(),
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
        prev_cb=WlSelCD(action="pg", page=page - 1).pack(),
        next_cb=WlSelCD(action="pg", page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_wishlists_bulk_export_fmt(page: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    "Markdown (.md)",
                    WlSelCD(action="exp_go", fmt="md", page=page).pack(),
                    emoji_key="list",
                )
            ],
            [
                _btn(
                    "HTML (.html)",
                    WlSelCD(action="exp_go", fmt="html", page=page).pack(),
                    emoji_key="list",
                )
            ],
            [
                _btn(
                    "Текст (.txt)",
                    WlSelCD(action="exp_go", fmt="txt", page=page).pack(),
                    emoji_key="list",
                )
            ],
            [
                _btn(
                    "JSON (.json)",
                    WlSelCD(action="exp_go", fmt="json", page=page).pack(),
                    emoji_key="list",
                )
            ],
            [
                _btn(
                    texts.BTN_BACK,
                    WlSelCD(action="pg", page=page).pack(),
                    emoji_key="back",
                ),
                _btn(
                    texts.BTN_MAIN_MENU,
                    MenuCD(action="main").pack(),
                    emoji_key="home",
                ),
            ],
        ]
    )


def kb_wishlists_bulk_delete_confirm(
    count: int, page: int
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    f"Да, удалить вишлисты ({count})",
                    WlSelCD(action="del_yes", page=page).pack(),
                    style="danger",
                    emoji_key="delete",
                )
            ],
            [
                _btn(
                    texts.BTN_CANCEL,
                    WlSelCD(action="pg", page=page).pack(),
                    emoji_key="cancel",
                )
            ],
        ]
    )
