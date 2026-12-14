from __future__ import annotations

from aiogram import Bot
from aiogram.client.session.middlewares.base import (
    BaseRequestMiddleware,
    NextRequestMiddlewareType,
)
from aiogram.methods.base import Response, TelegramMethod, TelegramType
from aiogram.types import InlineKeyboardMarkup

from wantwishbot.bot.misc import texts


def _build_lookup() -> list[tuple[str, str]]:
    """Возвращает пары (обычный эмодзи, id премиум-эмодзи) только для ключей, где id задан."""
    found: dict[str, str] = {}
    for custom_id, fallback in texts.EMOJI_IDS.values():
        if custom_id and fallback and fallback not in found:
            found[fallback] = custom_id
    return sorted(found.items(), key=lambda pair: len(pair[0]), reverse=True)


def _split_text(text: str, lookup: list[tuple[str, str]]) -> tuple[str, str] | None:
    """Отделяет обычный эмодзи в начале или в конце подписи, если он отделён пробелом."""
    stripped = text.strip()
    for emoji, custom_id in lookup:
        if stripped.startswith(emoji + " "):
            rest = stripped[len(emoji) :].strip()
            if rest:
                return rest, custom_id
        if stripped.endswith(" " + emoji):
            rest = stripped[: -len(emoji)].strip()
            if rest:
                return rest, custom_id
    return None


def iconize_markup(markup: InlineKeyboardMarkup) -> InlineKeyboardMarkup:
    """Заменяет обычные эмодзи в подписях кнопок на премиум-иконки.

    Работает только при texts.BUTTON_PREMIUM_ICONS = True.
    """
    if not texts.BUTTON_PREMIUM_ICONS:
        return markup
    lookup = _build_lookup()
    if not lookup:
        return markup

    changed = False
    rows = []
    for row in markup.inline_keyboard:
        new_row = []
        for button in row:
            if getattr(button, "icon_custom_emoji_id", None) is None:
                result = _split_text(button.text, lookup)
                if result is not None:
                    text, custom_id = result
                    button = button.model_copy(
                        update={"text": text, "icon_custom_emoji_id": custom_id}
                    )
                    changed = True
            new_row.append(button)
        rows.append(new_row)

    if not changed:
        return markup
    return markup.model_copy(update={"inline_keyboard": rows})


class PremiumIconMiddleware(BaseRequestMiddleware):
    """Перед отправкой запроса превращает обычные эмодзи на кнопках в премиум-иконки."""

    async def __call__(
        self,
        make_request: NextRequestMiddlewareType[TelegramType],
        bot: Bot,
        method: TelegramMethod[TelegramType],
    ) -> Response[TelegramType]:
        markup = getattr(method, "reply_markup", None)
        if isinstance(markup, InlineKeyboardMarkup):
            method.reply_markup = iconize_markup(markup)
        return await make_request(bot, method)
