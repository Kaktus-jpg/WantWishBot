from __future__ import annotations

from wantwishbot.bot.utils.helpers import (
    paginate,
    parse_quick_fields,
    parse_quick_wishes,
)


def test_parse_quick_fields_dash_and_colon() -> None:
    raw = "Цена - 2000\n📍 Где найти: Тридевятое царство\n🔗 Ссылка — https://example.com"
    fields = parse_quick_fields(raw)
    assert fields == [
        ("Цена", "2000"),
        ("📍 Где найти", "Тридевятое царство"),
        ("🔗 Ссылка", "https://example.com"),
    ]


def test_parse_quick_fields_single_plain_line_returns_empty() -> None:
    assert parse_quick_fields("Просто название поля") == []


def test_parse_quick_wishes_single_and_multiple() -> None:
    raw = (
        "Лего\n"
        "💎 Цена - 2000\n"
        "📍 Где найти: Тридевятое царство\n\n"
        "Наушники\n"
        "💰 Цена - 5000р"
    )
    items = parse_quick_wishes(raw)
    assert len(items) == 2
    assert items[0][0] == "Лего"
    assert items[0][1] == [
        ("💎 Цена", "2000"),
        ("📍 Где найти", "Тридевятое царство"),
    ]
    assert items[1][0] == "Наушники"
    assert items[1][1] == [("💰 Цена", "5000р")]


def test_paginate_bounds() -> None:
    data = list(range(1, 13))
    items, page, total = paginate(data, page=99, per_page=5)
    assert page == 3
    assert total == 3
    assert items == [11, 12]

    items0, page0, total0 = paginate([], page=1, per_page=5)
    assert items0 == []
    assert page0 == 1
    assert total0 == 1
