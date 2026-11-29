"""Turns a raw app list into a report: risk, category, removal candidates."""

from __future__ import annotations

import time
from collections import Counter

from .classifier import classify
from .safety import Risk, assess_app

SCHEMA = 1

# Large apps in these categories are probably in use, so they are not flagged for size alone.
_IN_USE = {"dev", "browser", "office", "communication", "security", "utility", "system"}


def evaluate(apps) -> list:
    rows = []
    for a in apps:
        asm = assess_app(a.name, a.publisher, a.size_mb)
        rows.append(
            {
                "name": a.name,
                "version": a.version,
                "publisher": a.publisher,
                "size_mb": round(a.size_mb, 1),
                "risk": asm.risk.name,
                "reason": asm.reason_key,
                "bloat": asm.bloat,
                "category": classify(a.name, a.publisher),
            }
        )
    return rows


def pick_candidates(rows) -> list:
    out = [
        r
        for r in rows
        if r["bloat"]
        or (
            r["risk"] == Risk.MEDIUM.name
            and r["reason"] == "reason.large"
            and r["category"] not in _IN_USE
        )
    ]
    out.sort(key=lambda r: (Risk[r["risk"]], -r["size_mb"]))
    return out


def profile_of(rows) -> Counter:
    return Counter(r["category"] for r in rows)


def build_report(apps) -> dict:
    return {
        "schema": SCHEMA,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "apps": evaluate(apps),
    }
