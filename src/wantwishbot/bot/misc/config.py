import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import DefaultKeyBuilder, RedisStorage
from aiogram.types import BotCommand, BotCommandScopeChat
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from ..database.requests import Database
from ..handlers.admin.broadcast import jobs
from ..handlers.dispatch import ADMIN, router
from . import settings, texts


async def register_commands(bot):
    commands=[BotCommand(command=k,description=v) for k,v in texts.COMMANDS.items() if k not in ADMIN]
    await bot.set_my_commands(commands)
    admins=commands+[BotCommand(command=k,description=v) for k,v in texts.COMMANDS.items() if k in ADMIN]
    for uid in settings.ADMIN_IDS:
        try:
            await bot.set_my_commands(admins,scope=BotCommandScopeChat(chat_id=uid))
        except (TelegramBadRequest,TelegramForbiddenError):
            continue


async def run():
    logging.basicConfig(level=logging.INFO)
    storage=RedisStorage.from_url(settings.REDIS_URL, key_builder=DefaultKeyBuilder(with_bot_id=True), state_ttl=86400, data_ttl=86400)
    dp=Dispatcher(storage=storage, events_isolation=storage.create_isolation(), db=Database(settings.DATABASE_PATH))
    dp.include_router(router)
    async with Bot(settings.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML)) as bot:
        try:
            await storage.redis.ping()
            await register_commands(bot)
            await dp.start_polling(bot,close_bot_session=False,allowed_updates=dp.resolve_used_update_types())
        finally:
            for task in tuple(jobs):
                task.cancel()
            await asyncio.gather(*tuple(jobs),return_exceptions=True)
            await storage.close()
