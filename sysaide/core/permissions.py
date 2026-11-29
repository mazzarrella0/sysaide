"""Session-only, deny-by-default permission system."""

from __future__ import annotations

from collections.abc import Callable
from enum import Enum

from ..i18n import t
from . import audit


class Permission(str, Enum):
    READ_APPS = "read_apps"
    READ_SYSTEM = "read_system"
    PROCESS_CONTROL = "process_control"
    UNINSTALL = "uninstall"
    POWER_SETTINGS = "power_settings"


# Only the least-sensitive level is on by default.
DEFAULT_GRANTED = {Permission.READ_APPS}


class PermissionManager:
    def __init__(self, ask: Callable[[str], str] = input):
        self._ask = ask
        self._granted = set(DEFAULT_GRANTED)

    def has(self, perm: Permission) -> bool:
        return perm in self._granted

    def require(self, perm: Permission) -> bool:
        if self.has(perm):
            return True
        try:
            answer = self._ask(t("perm.prompt", perm=t(f"perm.{perm.value}")))
        except (EOFError, KeyboardInterrupt):
            answer = ""
        ok = answer.strip().lower() in ("y", "yes", "ya")
        audit.log("permission", perm=perm.value, granted=ok, via="prompt")
        if ok:
            self._granted.add(perm)
        return ok

    def _set(self, perm: Permission, on: bool, via: str) -> None:
        if on:
            self._granted.add(perm)
        else:
            self._granted.discard(perm)
        audit.log("permission", perm=perm.value, granted=on, via=via)

    def grant(self, perm: Permission, via: str = "menu") -> None:
        self._set(perm, True, via)

    def revoke(self, perm: Permission, via: str = "menu") -> None:
        self._set(perm, False, via)

    def toggle(self, perm: Permission, via: str = "menu") -> bool:
        """Flip one permission. Returns the new state."""
        self._set(perm, not self.has(perm), via)
        return self.has(perm)

    def reset(self, via: str = "menu") -> None:
        """Back to the defaults (only the read-apps level on)."""
        self._granted = set(DEFAULT_GRANTED)
        audit.log("permission_reset", via=via)

    def snapshot(self) -> dict:
        return {p: p in self._granted for p in Permission}
