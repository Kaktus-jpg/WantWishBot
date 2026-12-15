from __future__ import annotations

import re

from aiogram import Bot
from aiogram.client.session.middlewares.base import (
    BaseRequestMiddleware,
    NextRequestMiddlewareType,
)
from aiogram.methods.base import Response, TelegramMethod, TelegramType
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.misc import texts

_PREFIX_CALLBACKS = ("wl:toggle_user_access:",)
_NUMBERED_RE = re.compile(r"^\d+\.\s")


def _emoji_by_id() -> dict[str, str]:
    return {custom_id: fb for custom_id, fb in texts.EMOJI_IDS.values() if custom_id}


def _all_fallbacks() -> list[str]:
    found = {fb for _, fb in texts.EMOJI_IDS.values() if fb}
    return sorted(found, key=len, reverse=True)


def _wish_status_ids() -> set[str]:
    """ID премиум-иконок статуса желания: они остаются премиум."""
    return {
        custom_id
        for key in ("done", "active")
        if (custom_id := texts.EMOJI_IDS[key][0])
    }


def _plain_status_button(
    button: InlineKeyboardButton, by_id: dict[str, str], fallbacks: list[str]
) -> InlineKeyboardButton:
    """Кнопки-статусы (списки с номерами, выбор доступа и желаний) — обычные эмодзи."""
    text = button.text
    marker: str | None = None
    icon_id = getattr(button, "icon_custom_emoji_id", None)
    if icon_id:
        if icon_id in _wish_status_ids() and not (
            button.callback_data or ""
        ).startswith(_PREFIX_CALLBACKS):
            return button
        marker = by_id.get(icon_id)
    else:
        for fallback in fallbacks:
            if text.startswith(fallback + " "):
                marker = fallback
                text = text[len(fallback) :].strip()
                break
    if marker is None:
        return button

    callback = button.callback_data or ""
    if callback.startswith(_PREFIX_CALLBACKS):
        new_text = f"{marker} {text}"
    elif _NUMBERED_RE.match(text):
        new_text = f"{text} {marker}"
    else:
        return button
    return button.model_copy(update={"text": new_text, "icon_custom_emoji_id": None})


def adjust_markup(markup: InlineKeyboardMarkup) -> InlineKeyboardMarkup:
    """Оставляет премиум-иконки на обычных кнопках, а на кнопках-статусах ставит обычные эмодзи."""
    if not texts.BUTTON_PREMIUM_ICONS:
        return markup
    by_id = _emoji_by_id()
    fallbacks = _all_fallbacks()
    rows = [
        [_plain_status_button(button, by_id, fallbacks) for button in row]
        for row in markup.inline_keyboard
    ]
    return markup.model_copy(update={"inline_keyboard": rows})


class PremiumIconMiddleware(BaseRequestMiddleware):
    """Перед отправкой запроса заменяет премиум-иконки на кнопках-статусах обычными эмодзи."""

    async def __call__(
        self,
        make_request: NextRequestMiddlewareType[TelegramType],
        bot: Bot,
        method: TelegramMethod[TelegramType],
    ) -> Response[TelegramType]:
        markup = getattr(method, "reply_markup", None)
        if isinstance(markup, InlineKeyboardMarkup):
            method.reply_markup = adjust_markup(markup)
        return await make_request(bot, method)
