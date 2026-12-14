from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn, _share_btn, kb_main_menu
from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.misc import share_texts, texts


def kb_main_menu_with_share() -> InlineKeyboardMarkup:
    """Главное меню с кнопкой «Поделиться» в самом конце."""
    rows = [list(row) for row in kb_main_menu().inline_keyboard]
    rows.append(
        [
            _btn(
                texts.BTN_SHARE_FRIEND_LINK,
                MenuCD(action="share_bot").pack(),
                emoji_key="share",
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_share_bot(link: str) -> InlineKeyboardMarkup:
    full_text = share_texts.BOT_SHARE_INVITE_TEXT.format(link=link)
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [_share_btn(texts.BTN_SHARE_FRIEND_LINK, full_text)],
            [
                _btn(
                    texts.BTN_MAIN_MENU,
                    MenuCD(action="main").pack(),
                    emoji_key="home",
                )
            ],
        ]
    )
