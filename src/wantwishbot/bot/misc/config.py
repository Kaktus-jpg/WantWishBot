from __future__ import annotations

import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.base import BaseStorage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.storage.redis import RedisStorage

from wantwishbot.bot.misc.settings import BOT_TOKEN, REDIS_URL

logger = logging.getLogger(__name__)


def create_bot() -> Bot:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set in .env")
    return Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_storage() -> BaseStorage:
    if REDIS_URL and not REDIS_URL.startswith("redis://host:port"):
        try:
            logger.info("Using RedisStorage: %s", REDIS_URL)
            return RedisStorage.from_url(REDIS_URL)
        except Exception as exc:
            logger.warning(
                "Failed to init RedisStorage (%s), falling back to MemoryStorage", exc
            )
    logger.info("Using MemoryStorage for FSM")
    return MemoryStorage()


def create_dispatcher() -> Dispatcher:
    return Dispatcher(storage=create_storage())
