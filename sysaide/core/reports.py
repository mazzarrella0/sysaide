"""Save and load scan reports as JSON under ~/.sysaide/reports/.

Report files are untrusted input: they are validated and rebuilt on load.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import audit
from .analysis import SCHEMA
from .classifier import CATEGORY_NAMES
from .safety import Risk

MAX_BYTES = 5_000_000
MAX_APPS = 5000
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")
_REASON_RE = re.compile(r"^reason\.[a-z_]+$")


class ReportError(ValueError):
    pass


def report_dir() -> Path:
    return audit.LOG_DIR / "reports"


def _clean_row(r) -> dict:
    if not isinstance(r, dict):
        raise ReportError("row")
    try:
        risk, reason = r["risk"], r["reason"]
        if risk not in Risk.__members__ or not _REASON_RE.match(reason):
            raise ReportError("row")
        size = float(r.get("size_mb", 0))
        cat = r.get("category", "other")
        return {
            "name": str(r["name"])[:200],
            "version": str(r.get("version", ""))[:60],
            "publisher": str(r.get("publisher", ""))[:120],
            "size_mb": size if size >= 0 else 0.0,
            "risk": risk,
            "reason": reason,
            "bloat": bool(r.get("bloat", False)),
            "category": cat if cat in CATEGORY_NAMES else "other",
        }
    except (KeyError, TypeError, ValueError) as e:
        raise ReportError("row") from e


def validate(data) -> dict:
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ReportError("schema")
    apps = data.get("apps")
    if not isinstance(apps, list) or len(apps) > MAX_APPS:
        raise ReportError("apps")
    created = data.get("created_at", "")
    return {
        "schema": SCHEMA,
        "created_at": created if isinstance(created, str) and _DATE_RE.match(created) else "",
        "apps": [_clean_row(r) for r in apps],
    }


def save(report: dict) -> Path:
    directory = report_dir()
    directory.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = directory / f"scan-{stamp}.json"
    n = 1
    while path.exists():
        path = directory / f"scan-{stamp}-{n}.json"
        n += 1
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
    audit.log("report_saved", file=path.name)
    return path


def load(path: Path) -> dict:
    try:
        if path.stat().st_size > MAX_BYTES:
            raise ReportError("size")
        return validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, ValueError) as e:
        if isinstance(e, ReportError):
            raise
        raise ReportError("unreadable") from e


def list_reports(limit: int = 20) -> list:
    """Valid reports, newest first, as (path, report) pairs. Bad files are skipped."""
    found = []
    for path in report_dir().glob("scan-*.json"):
        try:
            report = load(path)
            found.append((report["created_at"], path.stat().st_mtime_ns, path, report))
        except (ReportError, OSError):
            continue
    found.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [(path, report) for _, _, path, report in found[:limit]]
