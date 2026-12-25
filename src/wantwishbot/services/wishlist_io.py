from __future__ import annotations

import html
import io
import json
import re
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import PurePosixPath

from wantwishbot.bot.utils.helpers import parse_quick_wishes
from wantwishbot.services.parsers import normalize_links

_SUPPORTED_IMPORT_EXTS = {".md", ".markdown", ".html", ".htm", ".json", ".txt"}
_MAX_ZIP_FILES = 50
_MAX_ZIP_TOTAL_BYTES = 10 * 1024 * 1024

_A_TAG_RE = re.compile(
    r'<a\s+href="([^"]+)"[^>]*>(.*?)</a>', re.IGNORECASE | re.DOTALL
)
_MD_HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
_MD_WISH_RE = re.compile(r"^[-*]\s+(?:\[([ xX])\]\s+)?(.+?)\s*$")
_MD_FIELD_RE = re.compile(r"^\s{2,}[-*]\s+([^:]+):\s*(.+?)\s*$")
_TXT_SECTION_RE = re.compile(r"^\[(.+?)\]\s*$")
_TXT_WISH_RE = re.compile(
    r"^(?:\d+[.)]|[-*])\s+(?:(\[Исполнено\]|\[[xX]\])\s+)?(.+?)\s*$",
    re.IGNORECASE,
)
_TXT_FIELD_RE = re.compile(r"^\s{2,}([^:]+):\s*(.+?)\s*$")
_TXT_LINK_RE = re.compile(r"([^\s(][^()]*?)\s+\((https?://[^\s)]+)\)")


@dataclass(slots=True)
class ExportedField:
    name: str
    value: str


@dataclass(slots=True)
class ExportedWish:
    title: str
    is_fulfilled: bool = False
    fields: list[ExportedField] = field(default_factory=list)


@dataclass(slots=True)
class ExportedSection:
    title: str
    wishes: list[ExportedWish] = field(default_factory=list)


@dataclass(slots=True)
class ExportedWishlist:
    title: str
    wishes: list[ExportedWish] = field(default_factory=list)
    sections: list[ExportedSection] = field(default_factory=list)


def _html_links_to_md(text: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        url = html.unescape(match.group(1))
        label = html.unescape(match.group(2))
        return f"[{label}]({url})"

    return html.unescape(_A_TAG_RE.sub(_repl, text))


def _html_links_to_txt(text: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        url = html.unescape(match.group(1))
        label = html.unescape(match.group(2))
        if label == url:
            return url
        return f"{label} ({url})"

    return html.unescape(_A_TAG_RE.sub(_repl, text))


def _txt_links_to_html(text: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        label = html.escape(match.group(1).strip())
        url = html.escape(match.group(2).strip(), quote=True)
        return f'<a href="{url}">{label}</a>'

    converted = _TXT_LINK_RE.sub(_repl, text)
    if "<a " in converted:
        return converted
    return normalize_links(converted)


def _safe_filename(title: str, ext: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "_", title).strip(" ._")
    if not cleaned:
        cleaned = "wishlist"
    return f"{cleaned[:50]}.{ext}"


def export_wishlist_md(data: ExportedWishlist) -> tuple[str, bytes]:
    lines: list[str] = [f"# {data.title}", ""]
    for sec in data.sections:
        lines.append(f"## {sec.title}")
        lines.append("")
        for wish in sec.wishes:
            mark = "x" if wish.is_fulfilled else " "
            lines.append(f"- [{mark}] {wish.title}")
            for fld in wish.fields:
                lines.append(f"  - {fld.name}: {_html_links_to_md(fld.value)}")
        lines.append("")

    if data.wishes:
        if data.sections:
            lines.append("## Без папки")
            lines.append("")
        for wish in data.wishes:
            mark = "x" if wish.is_fulfilled else " "
            lines.append(f"- [{mark}] {wish.title}")
            for fld in wish.fields:
                lines.append(f"  - {fld.name}: {_html_links_to_md(fld.value)}")
        lines.append("")

    content = "\n".join(lines).rstrip() + "\n"
    return _safe_filename(data.title, "md"), content.encode("utf-8")


def export_wishlist_txt(data: ExportedWishlist) -> tuple[str, bytes]:
    lines: list[str] = [data.title, ""]
    for sec in data.sections:
        lines.append(f"[{sec.title}]")
        for idx, wish in enumerate(sec.wishes, start=1):
            prefix = "[Исполнено] " if wish.is_fulfilled else ""
            lines.append(f"{idx}. {prefix}{wish.title}")
            for fld in wish.fields:
                lines.append(f"  {fld.name}: {_html_links_to_txt(fld.value)}")
        lines.append("")

    if data.wishes:
        if data.sections:
            lines.append("[Без папки]")
        for idx, wish in enumerate(data.wishes, start=1):
            prefix = "[Исполнено] " if wish.is_fulfilled else ""
            lines.append(f"{idx}. {prefix}{wish.title}")
            for fld in wish.fields:
                lines.append(f"  {fld.name}: {_html_links_to_txt(fld.value)}")
        lines.append("")

    content = "\n".join(lines).rstrip() + "\n"
    return _safe_filename(data.title, "txt"), content.encode("utf-8")


def _render_html_wish(wish: ExportedWish) -> str:
    done = "1" if wish.is_fulfilled else "0"
    cls = "wish done" if wish.is_fulfilled else "wish"
    parts = [
        f'<li class="{cls}" data-fulfilled="{done}">',
        f'<span class="wish-title">{html.escape(wish.title)}</span>',
    ]
    if wish.fields:
        parts.append('<ul class="fields">')
        for fld in wish.fields:
            parts.append(
                f'<li><strong class="field-name">{html.escape(fld.name)}</strong>: '
                f'<span class="field-value">{fld.value}</span></li>'
            )
        parts.append("</ul>")
    parts.append("</li>")
    return "".join(parts)


def export_wishlist_html(data: ExportedWishlist) -> tuple[str, bytes]:
    title_esc = html.escape(data.title)
    blocks: list[str] = []
    for sec in data.sections:
        sec_esc = html.escape(sec.title)
        items = "\n".join(_render_html_wish(w) for w in sec.wishes)
        blocks.append(
            f'<section data-section="{sec_esc}">\n'
            f"<h2>{sec_esc}</h2>\n<ul>\n{items}\n</ul>\n</section>"
        )
    if data.wishes:
        items = "\n".join(_render_html_wish(w) for w in data.wishes)
        blocks.append(
            '<section data-unsectioned="1">\n'
            f"<ul>\n{items}\n</ul>\n</section>"
        )

    body = "\n".join(blocks)
    doc = (
        "<!DOCTYPE html>\n"
        '<html lang="ru">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{title_esc}</title>\n"
        "<style>"
        "body{font-family:system-ui,-apple-system,sans-serif;max-width:720px;"
        "margin:2rem auto;padding:0 1rem;line-height:1.5;color:#1f2328;}"
        "h1{border-bottom:1px solid #d0d7de;padding-bottom:.4rem;}"
        "h2{margin-top:1.5rem;color:#0969da;}"
        ".wish.done .wish-title{text-decoration:line-through;color:#656d76;}"
        ".fields{margin:.25rem 0 .75rem 1.2rem;color:#424a53;font-size:.95rem;}"
        "</style>\n</head>\n<body>\n"
        f"<h1>{title_esc}</h1>\n"
        f"{body}\n"
        "</body>\n</html>\n"
    )
    return _safe_filename(data.title, "html"), doc.encode("utf-8")


def export_wishlist_json(data: ExportedWishlist) -> tuple[str, bytes]:
    payload = {
        "format": "wantwishbot",
        "version": 1,
        "title": data.title,
        "sections": [
            {
                "title": sec.title,
                "wishes": [
                    {
                        "title": w.title,
                        "is_fulfilled": w.is_fulfilled,
                        "fields": [
                            {"name": f.name, "value": f.value} for f in w.fields
                        ],
                    }
                    for w in sec.wishes
                ],
            }
            for sec in data.sections
        ],
        "wishes": [
            {
                "title": w.title,
                "is_fulfilled": w.is_fulfilled,
                "fields": [{"name": f.name, "value": f.value} for f in w.fields],
            }
            for w in data.wishes
        ],
    }
    raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    return _safe_filename(data.title, "json"), raw


def export_wishlist(data: ExportedWishlist, fmt: str) -> tuple[str, bytes]:
    if fmt == "html":
        return export_wishlist_html(data)
    if fmt == "json":
        return export_wishlist_json(data)
    if fmt == "txt":
        return export_wishlist_txt(data)
    return export_wishlist_md(data)


def _decode_bytes(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1251"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _parse_json(text: str, fallback_title: str) -> ExportedWishlist:
    obj = json.loads(text)
    if not isinstance(obj, dict):
        raise ValueError("JSON root must be an object")
    title = str(obj.get("title") or fallback_title).strip()[:100] or fallback_title

    def _load_wish(item: object) -> ExportedWish | None:
        if not isinstance(item, dict):
            return None
        w_title = str(item.get("title") or "").strip()[:150]
        if not w_title:
            return None
        flds: list[ExportedField] = []
        raw_fields = item.get("fields")
        if isinstance(raw_fields, list):
            for f in raw_fields:
                if isinstance(f, dict):
                    fname = str(f.get("name") or "").strip()[:100]
                    fval = normalize_links(str(f.get("value") or "").strip())[:1000]
                    if fname and fval:
                        flds.append(ExportedField(fname, fval))
        return ExportedWish(
            title=w_title,
            is_fulfilled=bool(item.get("is_fulfilled", False)),
            fields=flds,
        )

    sections: list[ExportedSection] = []
    raw_sections = obj.get("sections")
    if isinstance(raw_sections, list):
        for sec in raw_sections:
            if not isinstance(sec, dict):
                continue
            s_title = str(sec.get("title") or "").strip()[:100]
            if not s_title:
                continue
            s_wishes = [
                w
                for raw_w in (sec.get("wishes") or [])
                if (w := _load_wish(raw_w)) is not None
            ]
            sections.append(ExportedSection(s_title, s_wishes))

    wishes = [
        w
        for raw_w in (obj.get("wishes") or [])
        if (w := _load_wish(raw_w)) is not None
    ]
    return ExportedWishlist(title=title, wishes=wishes, sections=sections)


class _WishlistHTMLParser(HTMLParser):
    def __init__(self, fallback_title: str) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.fallback_title = fallback_title
        self.wishes: list[ExportedWish] = []
        self.sections: list[ExportedSection] = []
        self._cur_section: ExportedSection | None = None
        self._cur_wish: ExportedWish | None = None
        self._in_tag: str | None = None
        self._buf: list[str] = []
        self._field_name: str = ""
        self._in_field_value = False
        self._field_val_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        t = tag.lower()
        if self._in_field_value:
            if t == "a" and attr_map.get("href"):
                href = html.escape(attr_map["href"] or "", quote=True)
                self._field_val_parts.append(f'<a href="{href}">')
            return
        if t in ("h1", "h2"):
            self._in_tag = t
            self._buf = []
        elif t == "section":
            if attr_map.get("data-unsectioned"):
                self._cur_section = None
        elif t == "li":
            cls = attr_map.get("class") or ""
            if "wish" in cls.split() or "data-fulfilled" in attr_map:
                done = attr_map.get("data-fulfilled") == "1" or "done" in cls.split()
                self._cur_wish = ExportedWish(title="", is_fulfilled=done)
        elif t == "span":
            cls = attr_map.get("class") or ""
            if "wish-title" in cls.split():
                self._in_tag = "wish-title"
                self._buf = []
            elif "field-value" in cls.split():
                self._in_field_value = True
                self._field_val_parts = []
        elif t == "strong":
            cls = attr_map.get("class") or ""
            if "field-name" in cls.split():
                self._in_tag = "field-name"
                self._buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if self._in_field_value:
            if t == "a":
                self._field_val_parts.append("</a>")
                return
            if t == "span":
                val = normalize_links("".join(self._field_val_parts).strip())[:1000]
                if self._cur_wish is not None and self._field_name and val:
                    self._cur_wish.fields.append(
                        ExportedField(self._field_name[:100], val)
                    )
                self._in_field_value = False
                self._field_name = ""
                self._field_val_parts = []
                return
        if t == "h1" and self._in_tag == "h1":
            txt = "".join(self._buf).strip()
            if txt and not self.title:
                self.title = txt[:100]
            self._in_tag = None
        elif t == "h2" and self._in_tag == "h2":
            txt = "".join(self._buf).strip()[:100]
            if txt and txt.lower() != "без папки":
                self._cur_section = ExportedSection(title=txt)
                self.sections.append(self._cur_section)
            else:
                self._cur_section = None
            self._in_tag = None
        elif t == "span" and self._in_tag == "wish-title":
            if self._cur_wish is not None:
                self._cur_wish.title = "".join(self._buf).strip()[:150]
            self._in_tag = None
        elif t == "strong" and self._in_tag == "field-name":
            self._field_name = "".join(self._buf).strip()[:100]
            self._in_tag = None
        elif t == "li" and self._cur_wish is not None and self._cur_wish.title:
            if self._cur_section is not None:
                self._cur_section.wishes.append(self._cur_wish)
            else:
                self.wishes.append(self._cur_wish)
            self._cur_wish = None

    def handle_data(self, data: str) -> None:
        if self._in_field_value:
            self._field_val_parts.append(html.escape(data))
        elif self._in_tag is not None:
            self._buf.append(data)


def _parse_html(text: str, fallback_title: str) -> ExportedWishlist:
    parser = _WishlistHTMLParser(fallback_title)
    parser.feed(text)
    return ExportedWishlist(
        title=parser.title or fallback_title,
        wishes=parser.wishes,
        sections=parser.sections,
    )


def _parse_txt(text: str, fallback_title: str) -> ExportedWishlist:
    title = ""
    wishes: list[ExportedWish] = []
    sections: list[ExportedSection] = []
    cur_section: ExportedSection | None = None
    cur_wish: ExportedWish | None = None
    seen_items = False

    for raw_line in text.splitlines():
        if not raw_line.strip():
            continue
        m_sec = _TXT_SECTION_RE.match(raw_line.strip())
        if m_sec:
            sec_title = m_sec.group(1).strip()[:100]
            if sec_title.lower() == "без папки":
                cur_section = None
            else:
                cur_section = ExportedSection(title=sec_title)
                sections.append(cur_section)
            cur_wish = None
            seen_items = True
            continue

        m_fld = _TXT_FIELD_RE.match(raw_line)
        if m_fld and cur_wish is not None:
            fname = m_fld.group(1).strip()[:100]
            fval = _txt_links_to_html(m_fld.group(2).strip())[:1000]
            if fname and fval:
                cur_wish.fields.append(ExportedField(fname, fval))
            continue

        m_wish = _TXT_WISH_RE.match(raw_line)
        if m_wish:
            done = m_wish.group(1) is not None
            w_title = m_wish.group(2).strip()[:150]
            if w_title:
                cur_wish = ExportedWish(title=w_title, is_fulfilled=done)
                if cur_section is not None:
                    cur_section.wishes.append(cur_wish)
                else:
                    wishes.append(cur_wish)
                seen_items = True
            continue

        if not title and not seen_items:
            title = raw_line.strip()[:100]

    if not wishes and not sections:
        quick = parse_quick_wishes(text)
        for w_title, flds in quick:
            wishes.append(
                ExportedWish(
                    title=w_title[:150],
                    fields=[ExportedField(n[:100], v[:1000]) for n, v in flds],
                )
            )
        title = fallback_title

    return ExportedWishlist(
        title=title or fallback_title,
        wishes=wishes,
        sections=sections,
    )


def _parse_markdown(text: str, fallback_title: str) -> ExportedWishlist:
    title = ""
    wishes: list[ExportedWish] = []
    sections: list[ExportedSection] = []
    cur_section: ExportedSection | None = None
    cur_wish: ExportedWish | None = None

    for raw_line in text.splitlines():
        m_head = _MD_HEADING_RE.match(raw_line)
        if m_head:
            level = len(m_head.group(1))
            heading = m_head.group(2).strip()
            if level == 1 and not title:
                title = heading[:100]
            elif level >= 2:
                if heading.lower() == "без папки":
                    cur_section = None
                else:
                    cur_section = ExportedSection(title=heading[:100])
                    sections.append(cur_section)
            cur_wish = None
            continue

        m_fld = _MD_FIELD_RE.match(raw_line)
        if m_fld and cur_wish is not None:
            fname = m_fld.group(1).strip()[:100]
            fval = normalize_links(m_fld.group(2).strip())[:1000]
            if fname and fval:
                cur_wish.fields.append(ExportedField(fname, fval))
            continue

        m_wish = _MD_WISH_RE.match(raw_line)
        if m_wish:
            done = (m_wish.group(1) or "").lower() == "x"
            w_title = m_wish.group(2).strip()[:150]
            if w_title:
                cur_wish = ExportedWish(title=w_title, is_fulfilled=done)
                if cur_section is not None:
                    cur_section.wishes.append(cur_wish)
                else:
                    wishes.append(cur_wish)

    if not wishes and not sections:
        quick = parse_quick_wishes(text)
        for w_title, flds in quick:
            wishes.append(
                ExportedWish(
                    title=w_title[:150],
                    fields=[ExportedField(n[:100], v[:1000]) for n, v in flds],
                )
            )

    return ExportedWishlist(
        title=title or fallback_title,
        wishes=wishes,
        sections=sections,
    )


def parse_wishlist_file(filename: str, raw_bytes: bytes) -> ExportedWishlist:
    text = _decode_bytes(raw_bytes).strip()
    if not text:
        raise ValueError("Файл пустой.")
    stem = PurePosixPath(filename).stem.strip()[:100] or "Импортированный вишлист"
    ext = PurePosixPath(filename).suffix.lower()

    if ext == ".json" or text.startswith("{"):
        return _parse_json(text, stem)
    if ext in (".html", ".htm") or text.lower().startswith(("<!doctype", "<html")):
        return _parse_html(text, stem)
    if ext == ".txt":
        return _parse_txt(text, stem)
    return _parse_markdown(text, stem)


def parse_wishlist_zip(raw_bytes: bytes) -> list[ExportedWishlist]:
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw_bytes))
    except zipfile.BadZipFile as exc:
        raise ValueError("Некорректный ZIP-архив.") from exc

    results: list[ExportedWishlist] = []
    total_read = 0
    processed = 0

    with zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            path = PurePosixPath(info.filename)
            if any(part == "__MACOSX" or part.startswith(".") for part in path.parts):
                continue
            if path.suffix.lower() not in _SUPPORTED_IMPORT_EXTS:
                continue
            if processed >= _MAX_ZIP_FILES:
                break
            if total_read + info.file_size > _MAX_ZIP_TOTAL_BYTES:
                raise ValueError("Слишком большой распакованный архив.")
            data = zf.read(info)
            total_read += len(data)
            processed += 1
            try:
                parsed = parse_wishlist_file(path.name, data)
            except Exception:
                continue
            has_wishes = bool(parsed.wishes) or any(
                s.wishes for s in parsed.sections
            )
            if has_wishes:
                results.append(parsed)

    return results
