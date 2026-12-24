from __future__ import annotations

from collections.abc import Sequence

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn, _pagination_row
from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.misc import texts
from wantwishbot.db.models import Wishlist


class IoCD(CallbackData, prefix="wlio"):
    action: str
    wishlist_id: int = 0
    fmt: str = ""
    page: int = 1


def add_io_buttons_to_wishlists(
    kb: InlineKeyboardMarkup, has_wishlists: bool
) -> InlineKeyboardMarkup:
    rows = [list(row) for row in kb.inline_keyboard]
    io_row: list[InlineKeyboardButton] = [
        _btn(
            "Импорт",
            IoCD(action="imp_ask").pack(),
            emoji_key="add",
        )
    ]
    if has_wishlists:
        io_row.append(
            _btn(
                "Экспорт",
                IoCD(action="exp_pick", page=1).pack(),
                emoji_key="share",
            )
        )
    main_cb = MenuCD(action="main").pack()
    idx = next(
        (
            i
            for i, row in enumerate(rows)
            if any(b.callback_data == main_cb for b in row)
        ),
        None,
    )
    if idx is None:
        rows.append(io_row)
    else:
        rows.insert(idx, io_row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_export_choose_wishlist(
    wishlists: Sequence[Wishlist],
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wl in enumerate(wishlists, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {wl.title}",
                    IoCD(action="exp_fmt", wishlist_id=wl.id).pack(),
                    emoji_key="public" if wl.is_public else "private",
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
        prev_cb=IoCD(action="exp_pick", page=page - 1).pack(),
        next_cb=IoCD(action="exp_pick", page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_export_format(wishlist_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    "Markdown (.md)",
                    IoCD(action="exp_go", wishlist_id=wishlist_id, fmt="md").pack(),
                    emoji_key="list",
                )
            ],
            [
                _btn(
                    "HTML (.html)",
                    IoCD(action="exp_go", wishlist_id=wishlist_id, fmt="html").pack(),
                    emoji_key="list",
                )
            ],
            [
                _btn(
                    "Текст (.txt)",
                    IoCD(action="exp_go", wishlist_id=wishlist_id, fmt="txt").pack(),
                    emoji_key="list",
                )
            ],
            [
                _btn(
                    "JSON (.json)",
                    IoCD(action="exp_go", wishlist_id=wishlist_id, fmt="json").pack(),
                    emoji_key="list",
                )
            ],
            [
                _btn(
                    texts.BTN_BACK,
                    IoCD(action="exp_pick", page=1).pack(),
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


def kb_export_file_nav(wishlist_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_BACK,
                    IoCD(action="file_back", wishlist_id=wishlist_id).pack(),
                    emoji_key="back",
                ),
                _btn(
                    texts.BTN_MAIN_MENU,
                    IoCD(action="file_main").pack(),
                    emoji_key="home",
                ),
            ]
        ]
    )


def kb_import_wait() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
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
        ]
    )
