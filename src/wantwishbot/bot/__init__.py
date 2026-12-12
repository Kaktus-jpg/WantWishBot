from __future__ import annotations

import asyncio
import logging

from aiogram import Bot
from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault

from wantwishbot.bot.database.engine import init_db
from wantwishbot.bot.handlers import router as root_router
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.config import create_bot, create_dispatcher
from wantwishbot.bot.misc.settings import ADMIN_IDS
from wantwishbot.bot.utils.middlewares import UserSyncMiddleware


async def _setup_commands(bot: Bot) -> None:
    user_cmds = [
        BotCommand(command=cmd, description=desc) for cmd, desc in texts.COMMANDS_USER
    ]
    await bot.set_my_commands(user_cmds, scope=BotCommandScopeDefault())

    admin_cmds = user_cmds + [
        BotCommand(command=cmd, description=desc) for cmd, desc in texts.COMMANDS_ADMIN
    ]
    for admin_id in ADMIN_IDS:
        try:
            await bot.set_my_commands(
                admin_cmds, scope=BotCommandScopeChat(chat_id=admin_id)
            )
        except Exception:
            logging.getLogger(__name__).debug(
                "Could not set admin commands for %s", admin_id
            )


async def run_bot() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    await init_db()

    bot = create_bot()
    dp = create_dispatcher()

    middleware = UserSyncMiddleware()
    dp.message.middleware(middleware)
    dp.callback_query.middleware(middleware)

    dp.include_router(root_router)
    await _setup_commands(bot)

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


def main() -> None:
    asyncio.run(run_bot())


if __name__ == "__main__":
    main()
