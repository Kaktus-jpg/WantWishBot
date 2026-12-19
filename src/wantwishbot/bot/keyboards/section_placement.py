from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup


def place_sections_after_wishes(
    kb: InlineKeyboardMarkup, section_count: int, wish_rows: int
) -> InlineKeyboardMarkup:
    """Переносит первые section_count строк (папки) под строки желаний.

    Строки желаний идут в клавиатуре сразу после папок, их количество
    равно числу желаний на текущей странице.
    """
    rows = [list(row) for row in kb.inline_keyboard]
    if section_count <= 0 or section_count > len(rows):
        return kb
    section_rows = rows[:section_count]
    rest = rows[section_count:]
    idx = max(0, min(wish_rows, len(rest)))
    return InlineKeyboardMarkup(
        inline_keyboard=rest[:idx] + section_rows + rest[idx:]
    )
