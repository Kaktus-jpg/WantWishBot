from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn
from wantwishbot.bot.keyboards.callbacks import MenuCD, SharedCD
from wantwishbot.bot.keyboards.wish_folders import FolderCD
from wantwishbot.bot.keyboards.wishlist_sections import SecCD
from wantwishbot.bot.misc import folder_texts as ft
from wantwishbot.bot.misc import section_texts as st


def apply_wish_back(
    kb: InlineKeyboardMarkup,
    wishlist_id: int,
    section_id: int,
    folder_id: int,
    page: int,
) -> InlineKeyboardMarkup:
    """Подменяет кнопку «Назад» в карточке желания на возврат в папку."""
    if not section_id and not folder_id:
        return kb
    if section_id:
        back_btn = _btn(
            st.BTN_BACK_TO_SECTION,
            SecCD(
                action="open",
                wishlist_id=wishlist_id,
                section_id=section_id,
                page=page,
            ).pack(),
            emoji_key="back",
        )
    else:
        back_btn = _btn(
            ft.BTN_BACK_TO_FOLDER,
            FolderCD(action="view", folder_id=folder_id, page=page).pack(),
            emoji_key="back",
        )

    main_cb = MenuCD(action="main").pack()
    rows = [list(row) for row in kb.inline_keyboard]
    for row in rows:
        if len(row) == 2 and row[1].callback_data == main_cb:
            row[0] = back_btn
            break
    return InlineKeyboardMarkup(inline_keyboard=rows)


def apply_shared_wish_back(
    kb: InlineKeyboardMarkup,
    wishlist_id: int,
    section_id: int,
    page: int,
    from_friend_id: int,
) -> InlineKeyboardMarkup:
    """Подменяет «Назад» и сохраняет section_id на кнопке брони в чужой папке."""
    if not section_id:
        return kb
    back_btn = _btn(
        st.BTN_BACK_TO_SECTION,
        SecCD(
            action="fopen",
            wishlist_id=wishlist_id,
            section_id=section_id,
            page=page,
            from_friend_id=from_friend_id,
        ).pack(),
        emoji_key="back",
    )
    main_cb = MenuCD(action="main").pack()
    rows = [list(row) for row in kb.inline_keyboard]
    for row in rows:
        for i, btn in enumerate(row):
            cb = btn.callback_data or ""
            if cb.startswith("sh:toggle_reserve:"):
                parsed = SharedCD.unpack(cb)
                row[i] = btn.model_copy(
                    update={
                        "callback_data": SharedCD(
                            action=parsed.action,
                            wishlist_id=parsed.wishlist_id,
                            wish_id=parsed.wish_id,
                            page=parsed.page,
                            from_friend_id=parsed.from_friend_id,
                            section_id=section_id,
                        ).pack()
                    }
                )
        if len(row) == 2 and row[1].callback_data == main_cb:
            row[0] = back_btn
    return InlineKeyboardMarkup(inline_keyboard=rows)
