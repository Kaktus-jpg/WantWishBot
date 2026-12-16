from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn
from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.keyboards.wish_folders import FolderCD
from wantwishbot.bot.misc import folder_texts as ft
from wantwishbot.bot.misc import texts


def add_select_all_button(kb: InlineKeyboardMarkup, page: int = 1) -> InlineKeyboardMarkup:
    """Добавляет кнопки «Выбрать» и «Папки» под кнопкой «Новое желание»."""
    rows = [list(row) for row in kb.inline_keyboard]
    select_row = [
        _btn(
            "Выбрать",
            MenuCD(action="wishes_pick", page=page).pack(),
            emoji_key="unselected",
        ),
        _btn(
            ft.BTN_FOLDERS,
            FolderCD(action="list").pack(),
            emoji_key="list",
        ),
    ]
    new_wish_cb = MenuCD(action="new_wish").pack()
    idx = next(
        (
            i
            for i, row in enumerate(rows)
            if any(b.callback_data == new_wish_cb for b in row)
        ),
        None,
    )
    if idx is None:
        rows.append(select_row)
    else:
        rows.insert(idx + 1, select_row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_wishes_all_actions(page: int = 1) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_BULK_MARK_DONE,
                    MenuCD(action="wishes_all_done", page=page).pack(),
                    emoji_key="done",
                )
            ],
            [
                _btn(
                    texts.BTN_BULK_MARK_ACTIVE,
                    MenuCD(action="wishes_all_active", page=page).pack(),
                    emoji_key="refresh",
                )
            ],
            [
                _btn(
                    texts.BTN_BULK_DELETE,
                    MenuCD(action="wishes_all_delete", page=page).pack(),
                    style="danger",
                    emoji_key="delete",
                )
            ],
            [
                _btn(
                    texts.BTN_BACK,
                    MenuCD(action="wishes", page=page).pack(),
                    emoji_key="back",
                ),
                _btn(
                    texts.BTN_MAIN_MENU,
                    MenuCD(action="main").pack(),
                    emoji_key="home",
                ),
            ],
        ],
    )


def kb_wishes_delete_confirm(count: int, page: int = 1) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_BULK_CONFIRM_DELETE.format(count=count),
                    MenuCD(action="wishes_all_delete_yes", page=page).pack(),
                    style="danger",
                    emoji_key="delete",
                )
            ],
            [
                _btn(
                    texts.BTN_CANCEL,
                    MenuCD(action="wishes_all", page=page).pack(),
                    emoji_key="cancel",
                )
            ],
        ],
    )
