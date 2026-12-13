from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS: set[int] = {
    int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()
}
REDIS_URL: str = os.getenv("REDIS_URL", "").strip()
DATABASE_URL: str = os.getenv(
    "DATABASE_URL", "sqlite+aiosqlite:///data/wantwishbot.sqlite3"
).strip()

ITEMS_PER_PAGE: int = 5
