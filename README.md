# ХочуВот (WantWishBot)

Telegram-бот на **aiogram 3.34.0** для создания вишлистов, обмена ссылками и анонимного бронирования подарков.

## Быстрый старт

1. Скопируйте `.env.template` в `.env` и заполните `BOT_TOKEN` и `ADMIN_IDS`.
2. Установите зависимости и запустите бота:

```bash
uv sync
uv run wantwishbot
```

## Форматирование и линтинг

```bash
uv run black src/
uv run ruff check src/
```

## Команды бота

- `/start` — главное меню
- `/wishlists` — мои вишлисты
- `/newwishlist` — создать вишлист
- `/wishes` — мои желания
- `/addwish` — добавить желание
- `/friends` — мои друзья
- `/addfriend` — добавить друга
- `/profile` — профиль
- `/cancel` — отменить текущее действие
- `/panel` — админ-панель (только для `ADMIN_IDS`)
