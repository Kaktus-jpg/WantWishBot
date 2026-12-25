from __future__ import annotations

import io
import zipfile

import pytest

from wantwishbot.services.wishlist_io import (
    ExportedField,
    ExportedSection,
    ExportedWish,
    ExportedWishlist,
    export_wishlist,
    parse_wishlist_file,
    parse_wishlist_zip,
)


def _sample(title: str = "День рождения") -> ExportedWishlist:
    return ExportedWishlist(
        title=title,
        sections=[
            ExportedSection(
                title="Техника",
                wishes=[
                    ExportedWish(
                        title="Наушники",
                        is_fulfilled=False,
                        fields=[
                            ExportedField("Цена", "5000"),
                            ExportedField(
                                "Ссылка", '<a href="https://ozon.ru">Озон</a>'
                            ),
                        ],
                    ),
                    ExportedWish(title="Мышка", is_fulfilled=True),
                ],
            )
        ],
        wishes=[
            ExportedWish(
                title="Книга",
                is_fulfilled=False,
                fields=[ExportedField("Автор", "Толкин")],
            )
        ],
    )


@pytest.mark.parametrize("fmt", ["md", "html", "json", "txt"])
def test_export_import_roundtrip(fmt: str) -> None:
    src = _sample()
    filename, raw = export_wishlist(src, fmt)
    assert filename.endswith(f".{fmt}")

    parsed = parse_wishlist_file(filename, raw)
    assert parsed.title == src.title
    assert len(parsed.sections) == 1
    assert parsed.sections[0].title == "Техника"
    assert [w.title for w in parsed.sections[0].wishes] == ["Наушники", "Мышка"]
    assert parsed.sections[0].wishes[0].is_fulfilled is False
    assert parsed.sections[0].wishes[1].is_fulfilled is True
    assert parsed.sections[0].wishes[0].fields[0].name == "Цена"
    assert parsed.sections[0].wishes[0].fields[0].value == "5000"
    assert 'href="https://ozon.ru"' in parsed.sections[0].wishes[0].fields[1].value
    assert [w.title for w in parsed.wishes] == ["Книга"]
    assert parsed.wishes[0].fields[0].value == "Толкин"


def test_zip_import_mixed_formats() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for idx, fmt in enumerate(["md", "html", "json", "txt"], start=1):
            fname, payload = export_wishlist(_sample(f"Список {idx}"), fmt)
            zf.writestr(fname, payload)
        zf.writestr("__MACOSX/._ignored.md", b"# Junk\n- item\n")
        zf.writestr("photo.png", b"\x89PNG\r\n")

    parsed_list = parse_wishlist_zip(buf.getvalue())
    assert [wl.title for wl in parsed_list] == [
        "Список 1",
        "Список 2",
        "Список 3",
        "Список 4",
    ]
