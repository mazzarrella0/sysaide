"""Tiny i18n: JSON files per language, English as fallback."""

from __future__ import annotations

import json
import locale
import os
from pathlib import Path

SUPPORTED = ("id", "en")
_DIR = Path(__file__).parent / "locales"
_current = "en"
_cache: dict = {}


def _load(code: str) -> dict:
    if code not in _cache:
        with open(_DIR / f"{code}.json", encoding="utf-8") as f:
            _cache[code] = json.load(f)
    return _cache[code]


def detect_language() -> str:
    env = os.environ.get("SYSAIDE_LANG", "").lower()
    if env in SUPPORTED:
        return env
    loc = (locale.getlocale()[0] or "").lower()
    return "id" if loc.startswith(("id", "indonesian")) else "en"


def set_language(code: str) -> None:
    global _current
    _current = code if code in SUPPORTED else "en"


def t(key: str, **kwargs) -> str:
    text = _load(_current).get(key) or _load("en").get(key) or key
    return text.format(**kwargs) if kwargs else text
