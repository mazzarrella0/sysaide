from sysaide.core import audit
from sysaide.core.permissions import DEFAULT_GRANTED, Permission, PermissionManager


def granted(pm):
    return {p for p, on in pm.snapshot().items() if on}


def test_defaults():
    assert granted(PermissionManager()) == DEFAULT_GRANTED


def test_toggle_flips_and_is_audited():
    pm = PermissionManager()
    assert pm.toggle(Permission.UNINSTALL) is True
    assert pm.has(Permission.UNINSTALL)
    assert pm.toggle(Permission.UNINSTALL) is False
    log = audit.LOG_FILE.read_text(encoding="utf-8")
    assert '"perm": "uninstall"' in log
    assert '"granted": true' in log
    assert '"granted": false' in log


def test_reset_returns_to_defaults():
    pm = PermissionManager()
    pm.grant(Permission.POWER_SETTINGS)
    pm.revoke(Permission.READ_APPS)
    pm.reset()
    assert granted(pm) == DEFAULT_GRANTED


def test_require_asks_when_off():
    assert PermissionManager(ask=lambda _: "y").require(Permission.READ_SYSTEM) is True
    assert PermissionManager(ask=lambda _: "n").require(Permission.READ_SYSTEM) is False
