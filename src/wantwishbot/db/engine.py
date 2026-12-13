from __future__ import annotations

from pathlib import Path

from sqlalchemy.engine.url import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from wantwishbot.config import DATABASE_URL
from wantwishbot.db.models import Base


def ensure_sqlite_dir(database_url: str) -> None:
    """Создаёт родительскую директорию для файловой SQLite БД."""
    url = make_url(database_url)
    if (
        url.drivername.startswith("sqlite")
        and url.database
        and url.database != ":memory:"
    ):
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)


engine: AsyncEngine = create_async_engine(DATABASE_URL, echo=False)
async_session: async_sessionmaker[AsyncSession] = async_sessionmaker(
    engine, expire_on_commit=False
)


async def init_db() -> None:
    """Инициализирует таблицы (для локального запуска; в проде схема управляется Alembic)."""
    ensure_sqlite_dir(DATABASE_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
