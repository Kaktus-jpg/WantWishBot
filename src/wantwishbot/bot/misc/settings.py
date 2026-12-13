from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


BOT_TOKEN: str = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS: set[int] = {
    int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()
}

REDIS_URL: str = os.getenv("REDIS_URL", "").strip()

BASE_DIR = Path(__file__).resolve().parents[4]  # корень WantWishBot/
DEFAULT_DB_PATH = BASE_DIR / "data" / "wantwishbot.sqlite3"
DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)

DATABASE_URL: str = os.getenv(
    "DATABASE_URL", f"sqlite+aiosqlite:///{DEFAULT_DB_PATH.as_posix()}"
)

ITEMS_PER_PAGE: int = 5
