from __future__ import annotations

import asyncio
import logging
import time
from urllib.parse import urlparse

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.base import BaseStorage, DefaultKeyBuilder
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault
from aiogram.utils.chat_action import ChatActionMiddleware

from wantwishbot.bot.handlers import router as root_router
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.io_texts import IO_COMMANDS_USER
from wantwishbot.bot.utils.middlewares import UserSyncMiddleware
from wantwishbot.bot.utils.premium_icons import PremiumIconMiddleware
from wantwishbot.config import ADMIN_IDS, BOT_TOKEN, DATABASE_URL, REDIS_URL
from wantwishbot.db.engine import init_db

logger = logging.getLogger("bot.entrypoint")


class StartupError(RuntimeError):
    """Ошибка запуска с сообщением, безопасным для вывода в лог."""


def configure_logger() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)-8s | %(asctime)s | %(name)-20s | %(funcName)-15s:%(lineno)-3d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger.setLevel(logging.INFO)


def _all_user_commands() -> list[tuple[str, str]]:
    base = list(texts.COMMANDS_USER)
    existing = {cmd for cmd, _ in base}
    extra = [(cmd, desc) for cmd, desc in IO_COMMANDS_USER if cmd not in existing]
    anchor = next((i for i, (cmd, _) in enumerate(base) if cmd == "help"), len(base))
    return base[:anchor] + extra + base[anchor:]


async def setup_commands(bot: Bot) -> None:
    all_user = _all_user_commands()
    user_cmds = [
        BotCommand(command=cmd, description=desc) for cmd, desc in all_user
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
            logger.debug("Не удалось установить админ-команды для %s", admin_id)


async def on_startup(dispatcher: Dispatcher, bot: Bot) -> None:
    me = await bot.get_me()
    logger.info(
        "Бот запущен: @%s (id=%d, name=%s)",
        me.username,
        me.id,
        me.full_name,
    )


async def on_shutdown(dispatcher: Dispatcher) -> None:
    logger.info("Остановка бота: закрытие соединений...")


def create_dispatcher(storage: BaseStorage) -> Dispatcher:
    dp = Dispatcher(storage=storage)

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    user_sync = UserSyncMiddleware()
    dp.message.middleware(user_sync)
    dp.callback_query.middleware(user_sync)
    dp.message.middleware(ChatActionMiddleware())

    dp.include_router(root_router)
    return dp


async def _run_polling(bot: Bot, storage: BaseStorage) -> None:
    async with bot:
        logger.info("Инициализация БД: %s", DATABASE_URL)
        await init_db()
        logger.info("БД готова к работе.")

        await setup_commands(bot)
        logger.info(
            "Команды зарегистрированы: user=%d, admin=%d (админов: %d)",
            len(_all_user_commands()),
            len(texts.COMMANDS_ADMIN),
            len(ADMIN_IDS),
        )

        dp = create_dispatcher(storage)
        logger.info("Запуск polling (storage=%s)...", type(storage).__name__)
        await dp.start_polling(bot, close_bot_session=False)


async def main() -> None:
    if not BOT_TOKEN:
        raise StartupError("Задайте BOT_TOKEN в .env перед запуском бота.")

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML,
            link_preview_is_disabled=True,
        ),
    )
    bot.session.middleware(PremiumIconMiddleware())

    if REDIS_URL:
        from aiogram.fsm.storage.redis import RedisStorage
        from redis import asyncio as aioredis
        from redis.exceptions import (
            AuthenticationError,
            ConnectionError,
            RedisError,
        )
        from redis.exceptions import (
            TimeoutError as RedisTimeoutError,
        )

        parsed = urlparse(REDIS_URL)
        safe_redis_target = (
            f"{parsed.hostname}:{parsed.port or 6379}{parsed.path or '/0'}"
        )
        logger.info("Подключение к Redis: %s", safe_redis_target)

        try:
            redis_client = aioredis.Redis.from_url(REDIS_URL, decode_responses=True)
        except ValueError:
            raise StartupError(
                "Некорректный REDIS_URL. Проверьте схему, порт и номер БД."
            ) from None

        async with redis_client as redis:
            started_at = time.perf_counter()
            try:
                if not await asyncio.wait_for(redis.ping(), timeout=5):
                    raise StartupError(
                        "Redis не подтвердил готовность: PING не вернул OK."
                    )
            except AuthenticationError:
                raise StartupError(
                    "Redis отклонил учётные данные. Проверьте REDIS_URL."
                ) from None
            except (TimeoutError, RedisTimeoutError):
                raise StartupError(
                    "Redis не ответил на проверку PING за 5 секунд."
                ) from None
            except ConnectionError:
                raise StartupError(
                    "Не удалось подключиться к Redis. Проверьте адрес и порт."
                ) from None
            except RedisError as exc:
                raise StartupError(
                    f"Ошибка Redis при PING: {type(exc).__name__}."
                ) from None

            ping_ms = (time.perf_counter() - started_at) * 1000
            logger.info("Redis доступен (PING: %.1f ms).", ping_ms)

            storage = RedisStorage(
                redis,
                key_builder=DefaultKeyBuilder(with_bot_id=True, with_destiny=True),
            )
            await _run_polling(bot, storage)
    else:
        logger.info("REDIS_URL не задан — используется MemoryStorage.")
        await _run_polling(bot, MemoryStorage())

    logger.info("Бот остановлен.")


def run() -> None:
    configure_logger()
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Запуск прерван пользователем.")
    except StartupError as exc:
        logger.error("%s", exc)
        raise SystemExit(1) from None
    except Exception:
        logger.exception("Бот завершился с ошибкой.")
        raise SystemExit(1) from None


if __name__ == "__main__":
    run()
