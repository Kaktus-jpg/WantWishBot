from __future__ import annotations

import html
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, TelegramObject

from wantwishbot.bot.database.requests import upsert_user
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ADMIN_IDS
from wantwishbot.bot.utils.debug_state import debug_manager

logger = logging.getLogger(__name__)


class UserSyncMiddleware(BaseMiddleware):
    """Синхронизирует данные пользователя в БД и отправляет дебаг-логи админам."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user = None
        event_type = type(event).__name__
        payload = ""

        if isinstance(event, Message) and event.from_user:
            tg_user = event.from_user
            payload = event.text or event.caption or f"<{event.content_type}>"
        elif isinstance(event, CallbackQuery) and event.from_user:
            tg_user = event.from_user
            payload = event.data or ""

        if tg_user is not None:
            db_user = await upsert_user(
                tg_id=tg_user.id,
                first_name=tg_user.first_name,
                last_name=tg_user.last_name,
                username=tg_user.username,
            )
            data["db_user"] = db_user

            if debug_manager.enabled and tg_user.id not in ADMIN_IDS:
                bot: Bot | None = data.get("bot")
                fsm: FSMContext | None = data.get("state")
                state_name = await fsm.get_state() if fsm else None
                if bot is not None:
                    log_text = texts.ADMIN_DEBUG_LOG_MESSAGE.format(
                        user_label=html.escape(db_user.display_label),
                        tg_id=tg_user.id,
                        event_type=html.escape(event_type),
                        state=html.escape(str(state_name or "None")),
                        payload=html.escape(payload[:200]),
                    )
                    for admin_id in ADMIN_IDS:
                        try:
                            await bot.send_message(admin_id, log_text)
                        except Exception:
                            logger.debug("Failed to send debug log to %s", admin_id)

        return await handler(event, data)
