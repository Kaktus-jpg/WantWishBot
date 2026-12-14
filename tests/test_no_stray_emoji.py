from __future__ import annotations

import re
from pathlib import Path

EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]"
)
SRC_DIR = Path(__file__).resolve().parents[1] / "src" / "wantwishbot"
ALLOWED = {SRC_DIR / "bot" / "misc" / "texts.py"}


def test_emoji_only_in_texts_module() -> None:
    offenders: list[str] = []
    for path in sorted(SRC_DIR.rglob("*.py")):
        if path in ALLOWED:
            continue
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            if EMOJI_RE.search(line):
                offenders.append(f"{path.relative_to(SRC_DIR)}:{lineno}")
    assert not offenders, "Эмодзи вне texts.py: " + ", ".join(offenders)
