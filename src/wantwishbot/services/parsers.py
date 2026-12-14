from __future__ import annotations

import math
import re

from wantwishbot.config import ITEMS_PER_PAGE

_FIELD_LINE_RE = re.compile(r"^\s*(.+?)\s*(?:—|–|-|:)\s+(.+?)\s*$")

_URL = r"""(?:https?|tg)://[^\s<>"']+?"""
_HTML_LINK_RE = re.compile(
    r"""&lt;a\s+href\s*=\s*(?:"|'|&quot;)\s*("""
    + _URL
    + r""")\s*(?:"|'|&quot;)\s*&gt;([^\n]+?)&lt;/a&gt;""",
    re.IGNORECASE,
)
_MD_LINK_RE = re.compile(
    r"\\?\[([^\[\]\n]+?)\\?\]\\?\(\s*(" + _URL + r")\s*\\?\)"
)


def normalize_links(html_text: str) -> str:
    """Превращает Markdown- и HTML-ссылки, набранные текстом, в теги <a href>.

    Работает с message.html_text: там набранный пользователем HTML уже экранирован.
    Поддерживаются схемы http, https и tg. Вшитые ссылки Telegram не затрагиваются.
    """
    text = _HTML_LINK_RE.sub(
        lambda m: f'<a href="{m.group(1)}">{m.group(2)}</a>', html_text
    )
    return _MD_LINK_RE.sub(
        lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', text
    )


def paginate[T](
    items: list[T], page: int, per_page: int = ITEMS_PER_PAGE
) -> tuple[list[T], int, int]:
    """Возвращает (срез_элементов, текущая_страница, всего_страниц)."""
    total_pages = max(1, math.ceil(len(items) / per_page))
    safe_page = max(1, min(page, total_pages))
    start = (safe_page - 1) * per_page
    end = start + per_page
    return items[start:end], safe_page, total_pages


def parse_quick_fields(html_text: str) -> list[tuple[str, str]]:
    """
    Парсит строки вида 'Поле - Значение' или 'Поле: Значение'.
    Работает с message.html_text, чтобы сохранять ссылки <a href="...">тык</a>.
    Ссылки в Markdown и HTML, набранные текстом, тоже превращаются в <a href>.
    """
    parsed: list[tuple[str, str]] = []
    for line in normalize_links(html_text).splitlines():
        line = line.strip()
        if not line:
            continue
        match = _FIELD_LINE_RE.match(line)
        if not match:
            return []
        name = match.group(1).strip()[:100]
        value = match.group(2).strip()[:1000]
        if not name or not value:
            return []
        parsed.append((name, value))
    return parsed


def parse_quick_wishes(html_text: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """
    Парсит сразу несколько желаний с характеристиками, разделённых пустой строкой:
        Лего
        Цена - 2000р
        Где найти: Москва

        Наушники
        Цена - 5000р
    Желания возвращаются в том порядке, в котором они указаны в сообщении.
    Ссылки в Markdown и HTML, набранные текстом, тоже превращаются в <a href>.
    """
    blocks = re.split(r"\n\s*\n", normalize_links(html_text).strip())
    results: list[tuple[str, list[tuple[str, str]]]] = []

    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        title = re.sub(r"<[^>]+>", "", lines[0]).strip()[:150]
        if not title:
            continue
        fields: list[tuple[str, str]] = []
        for ln in lines[1:]:
            match = _FIELD_LINE_RE.match(ln)
            if match:
                name = match.group(1).strip()[:100]
                value = match.group(2).strip()[:1000]
                if name and value:
                    fields.append((name, value))
            else:
                if not fields:
                    extra_title = re.sub(r"<[^>]+>", "", ln).strip()[:150]
                    if extra_title:
                        results.append((title, []))
                        title = extra_title
                        continue
        results.append((title, fields))
    return results
