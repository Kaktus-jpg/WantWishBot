from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn, _pagination_row
from wantwishbot.bot.keyboards.callbacks import MenuCD, WishlistCD
from wantwishbot.bot.keyboards.wish_folders import FolderCD
from wantwishbot.bot.misc import folder_texts as ft
from wantwishbot.bot.misc import texts
from wantwishbot.db.repositories.wishlist_access import WishlistViewerEntry

_SOURCE_BADGE: dict[str, str] = {
    "friend": "друг",
    "link": "по ссылке",
    "both": "друг, ссылка",
}


def add_access_button_to_settings(
    kb: InlineKeyboardMarkup, wishlist_id: int, page: int = 1
) -> InlineKeyboardMarkup:
    """Добавляет кнопки «Кто имеет доступ» и «Сгруппировать в папку» в настройки вишлиста."""
    rows = [list(row) for row in kb.inline_keyboard]
    access_row = [
        _btn(
            texts.BTN_WHO_HAS_ACCESS,
            WishlistCD(action="access", wishlist_id=wishlist_id, page=1).pack(),
            emoji_key="friends",
        )
    ]
    group_row = [
        _btn(
            ft.BTN_GROUP_IN_WISHLIST,
            FolderCD(action="wl_group", wishlist_id=wishlist_id).pack(),
            emoji_key="list",
        )
    ]
    insert_idx = max(0, len(rows) - 1)
    rows.insert(insert_idx, access_row)
    rows.insert(insert_idx + 1, group_row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_wishlist_access_list(
    wishlist_id: int,
    entries: list[WishlistViewerEntry],
    page: int,
    total_pages: int,
    nicknames: dict[int, str] | None = None,
) -> InlineKeyboardMarkup:
    nick_map = nicknames or {}
    rows: list[list[InlineKeyboardButton]] = []

    for entry in entries:
        label = nick_map.get(entry.user.id) or entry.user.display_label
        if entry.is_restricted:
            btn_text = f"{label} (ограничен)"
            emoji_key = "blocked"
        else:
            btn_text = f"{label} ({_SOURCE_BADGE[entry.source]})"
            emoji_key = "done"
        rows.append(
            [
                _btn(
                    btn_text,
                    WishlistCD(
                        action="toggle_user_access",
                        wishlist_id=wishlist_id,
                        user_id=entry.user.id,
                        page=page,
                    ).pack(),
                    emoji_key=emoji_key,
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_BACK,
                WishlistCD(
                    action="settings", wishlist_id=wishlist_id, page=1
                ).pack(),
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
            action="access", wishlist_id=wishlist_id, page=page - 1
        ).pack(),
        next_cb=WishlistCD(
            action="access", wishlist_id=wishlist_id, page=page + 1
        ).pack(),
    )
    if pag:
        rows.append(pag)

    return InlineKeyboardMarkup(inline_keyboard=rows)
