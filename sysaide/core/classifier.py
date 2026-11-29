"""Rule-based categorisation of installed apps."""

from __future__ import annotations

import re
from collections import Counter

from .safety import Risk, assess_app

_CATEGORIES = {
    "gaming": r"steam|epic games|riot|battle\.net|geforce|origin|ubisoft|gog galaxy|minecraft|valorant|genshin|xbox",
    "dev": r"python|git\b|github|visual studio|vs code|vscode|node\.?js|docker|jetbrains|pycharm|intellij|android studio|postman|cmake|java|jdk|wsl|anaconda",
    "office": r"office|word|excel|powerpoint|libreoffice|acrobat|adobe reader|notion|onenote|wps",
    "browser": r"chrome|firefox|edge\b|brave|opera|vivaldi",
    "media": r"vlc|photoshop|premiere|davinci|obs|audacity|blender|figma|canva|spotify|adobe|capcut|handbrake",
    "communication": r"zoom|teams|discord|slack|whatsapp|telegram|skype|line\b|webex",
    "security": r"defender|antivirus|mcafee|norton|kaspersky|malwarebytes|bitdefender|vpn",
    "utility": r"7-zip|winrar|everything|powertoys|sharex|treesize|ccleaner|teamviewer|anydesk|notepad\+\+",
}
_COMPILED = {k: re.compile(v, re.I) for k, v in _CATEGORIES.items()}
CATEGORY_NAMES = (*_CATEGORIES, "system", "other")


def classify(name: str, publisher: str = "") -> str:
    if assess_app(name, publisher).risk == Risk.BLOCKED:
        return "system"
    text = f"{name} {publisher}"
    for cat, rx in _COMPILED.items():
        if rx.search(text):
            return cat
    return "other"


def build_profile(apps) -> Counter:
    return Counter(classify(a.name, a.publisher) for a in apps)
