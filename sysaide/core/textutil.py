"""Small helpers for showing untrusted text safely."""

from __future__ import annotations


def sanitize(value) -> str:
    """Drop control and escape characters so scanned data cannot drive the terminal."""
    out = []
    for ch in str(value):
        if ch.isprintable():
            out.append(ch)
        elif ch.isspace():
            out.append(" ")
    return "".join(out)


def fmt_size(mb: float) -> str:
    if not mb:
        return "-"
    return f"{mb / 1024:.1f} GB" if mb >= 1024 else f"{mb:.0f} MB"
