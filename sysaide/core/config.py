"""Tiny preferences file. Stores language only. Permissions are never persisted."""

from __future__ import annotations

import json
from pathlib import Path

from ..i18n import SUPPORTED
from . import audit


def config_file() -> Path:
    return audit.LOG_DIR / "config.json"


def get_lang() -> str | None:
    try:
        data = json.loads(config_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    lang = data.get("lang") if isinstance(data, dict) else None
    return lang if lang in SUPPORTED else None


def set_lang(code: str) -> bool:
    if code not in SUPPORTED:
        return False
    try:
        audit.LOG_DIR.mkdir(parents=True, exist_ok=True)
        config_file().write_text(json.dumps({"lang": code}), encoding="utf-8")
    except OSError:
        return False
    return True
