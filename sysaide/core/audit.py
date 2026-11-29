"""Append-only JSONL audit log at ~/.sysaide/audit.log."""

from __future__ import annotations

import json
import time
from pathlib import Path

LOG_DIR = Path.home() / ".sysaide"
LOG_FILE = LOG_DIR / "audit.log"


def log(event: str, **data) -> None:
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **data}
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass  # logging must never crash the tool
