from __future__ import annotations

import re
from pathlib import Path

from wantwishbot.bot.misc import texts

SRC_DIR = Path(__file__).resolve().parents[1] / "src" / "wantwishbot"

ATTR_RE = re.compile(r"\btexts\.([A-Za-z_][A-Za-z0-9_]*)")
EMOJI_KEY_RE = re.compile(
    r"(?:\b(?:raw_em|em|btn_emoji)\(\s*|emoji_key\s*=\s*)[\"'](\w+)[\"']"
)


def test_all_texts_attributes_exist() -> None:
    missing: list[str] = []
    for path in sorted(SRC_DIR.rglob("*.py")):
        content = path.read_text(encoding="utf-8")
        for name in set(ATTR_RE.findall(content)):
            if not hasattr(texts, name):
                missing.append(f"{path.relative_to(SRC_DIR)}: texts.{name}")
    assert not missing, "Нет в texts.py: " + ", ".join(missing)


def test_all_emoji_keys_exist() -> None:
    missing: list[str] = []
    for path in sorted(SRC_DIR.rglob("*.py")):
        content = path.read_text(encoding="utf-8")
        for key in set(EMOJI_KEY_RE.findall(content)):
            if key not in texts.EMOJI_IDS:
                missing.append(f"{path.relative_to(SRC_DIR)}: {key}")
    assert not missing, "Нет эмодзи-ключа в EMOJI_IDS: " + ", ".join(missing)
