"""Hardcoded safety layer. AI output must NEVER override this module."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import IntEnum


class Risk(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    BLOCKED = 4


# Windows processes that must never be killed.
PROTECTED_PROCESSES = {
    "system",
    "system idle process",
    "registry",
    "memory compression",
    "smss.exe",
    "csrss.exe",
    "wininit.exe",
    "winlogon.exe",
    "services.exe",
    "lsass.exe",
    "svchost.exe",
    "dwm.exe",
    "explorer.exe",
    "fontdrvhost.exe",
    "sihost.exe",
    "taskhostw.exe",
    "ctfmon.exe",
    "runtimebroker.exe",
    "searchhost.exe",
    "startmenuexperiencehost.exe",
    "shellexperiencehost.exe",
    "msmpeng.exe",
    "securityhealthservice.exe",
    "audiodg.exe",
    "spoolsv.exe",
    "wudfhost.exe",
    "dllhost.exe",
    "conhost.exe",
    "lsaiso.exe",
    "python.exe",
}

# App names that are core components / drivers / runtimes -> never removable.
_BLOCKED_NAME_PATTERNS = [
    re.compile(p, re.I)
    for p in (
        r"driver",
        r"firmware",
        r"\bbios\b",
        r"chipset",
        r"webview2",
        r"\.net (runtime|desktop|core|framework)",
        r"windows desktop runtime",
        r"\.net( core)? (host|hostfxr|sdk|toolset|apphost)",
        r"asp\.net",
        r"visual c\+\+.*redistributable",
        r"windows (sdk|software development kit)",
        r"microsoft update health",
        r"intel.*(graphics|management engine|serial io|wireless|bluetooth|rapid|dynamic)",
        r"nvidia.*(graphics|physx)",
        r"realtek",
        r"waves ?maxx",
        r"killer",
        r"synaptics|touchpad|precision touch",
    )
]

# Vendor software: removable in theory but can break hotkeys/battery/drivers.
_VENDOR_PUBLISHERS = re.compile(r"dell|intel|nvidia|amd|realtek|synaptics|qualcomm|waves", re.I)
_VENDOR_NAMES = re.compile(r"dell (power manager|optimizer|command|update|display manager)", re.I)

# Typical optional/preinstalled apps on consumer laptops (incl. Dell).
_BLOAT_PATTERNS = [
    re.compile(p, re.I)
    for p in (
        r"mcafee",
        r"norton",
        r"dell customer connect",
        r"dell digital delivery",
        r"my dell",
        r"dell mobile connect",
        r"dell supportassist.*remediation",
        r"candy crush",
        r"wildtangent",
        r"dropbox (promotion|offer)",
        r"expressvpn trial",
        r"booking\.com",
        r"tiktok",
        r"spotify.*(preinstalled)?$",
    )
]


@dataclass(frozen=True)
class Assessment:
    risk: Risk
    reason_key: str
    bloat: bool = False


def is_protected_process(name: str) -> bool:
    return (name or "").lower() in PROTECTED_PROCESSES


def assess_app(name: str, publisher: str = "", size_mb: float = 0.0) -> Assessment:
    if any(p.search(name) for p in _BLOCKED_NAME_PATTERNS):
        return Assessment(Risk.BLOCKED, "reason.blocked")
    if _VENDOR_NAMES.search(name):
        return Assessment(Risk.HIGH, "reason.vendor")
    if any(p.search(name) for p in _BLOAT_PATTERNS):
        return Assessment(Risk.LOW, "reason.bloat", bloat=True)
    if re.search(r"microsoft", publisher or "", re.I) or re.match(r"microsoft ", name, re.I):
        return Assessment(Risk.HIGH, "reason.microsoft")
    if _VENDOR_PUBLISHERS.search(publisher or ""):
        return Assessment(Risk.HIGH, "reason.vendor")
    if size_mb >= 1024:
        return Assessment(Risk.MEDIUM, "reason.large")
    return Assessment(Risk.MEDIUM, "reason.unknown")
