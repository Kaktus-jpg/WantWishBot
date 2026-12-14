from __future__ import annotations

from wantwishbot.services.parsers import (
    normalize_links,
    parse_quick_fields,
    parse_quick_wishes,
)

LINK = '<a href="https://ozon.ru/p/1">озон</a>'


def test_markdown_link_becomes_anchor() -> None:
    assert normalize_links("[озон](https://ozon.ru/p/1)") == LINK


def test_escaped_markdown_link_becomes_anchor() -> None:
    assert normalize_links(r"\[озон\]\(https://ozon.ru/p/1\)") == LINK


def test_escaped_html_link_becomes_anchor() -> None:
    text = '&lt;a href="https://ozon.ru/p/1"&gt;озон&lt;/a&gt;'
    assert normalize_links(text) == LINK


def test_unsafe_scheme_is_left_untouched() -> None:
    text = "[x](javascript:alert(1))"
    assert normalize_links(text) == text


def test_existing_anchor_is_not_changed() -> None:
    assert normalize_links(LINK) == LINK


def test_quick_wish_with_markdown_link() -> None:
    parsed = parse_quick_wishes("Лего\nссылка - [озон](https://ozon.ru/p/1)")
    assert parsed == [("Лего", [("ссылка", LINK)])]


def test_quick_fields_with_html_link() -> None:
    parsed = parse_quick_fields(
        'Ссылка: &lt;a href="https://ozon.ru/p/1"&gt;озон&lt;/a&gt;'
    )
    assert parsed == [("Ссылка", LINK)]
