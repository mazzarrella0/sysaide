import io

from rich.console import Console

from sysaide import ui
from sysaide.core import config, reports, scanner
from sysaide.core.permissions import DEFAULT_GRANTED, Permission, PermissionManager

APPS = [
    scanner.App("McAfee LiveSafe", "1", "McAfee", 900),
    scanner.App("[red]Evil[/red]", "1", "x", 2000),
    scanner.App("Visual Studio Code", "1", "Microsoft", 1500),
]


def drive(*answers, perms=None):
    """Run the menu with scripted choices. Returns the screen text."""
    buf = io.StringIO()
    console = Console(file=buf, width=100, force_terminal=False, color_system=None)
    it = iter(answers)

    def choose(title, items, default=None):
        return next(it)

    code = ui.run(perms or PermissionManager(), console, choose, lambda: None)
    assert code == 0
    return buf.getvalue()


def granted(perms):
    return {p for p, on in perms.snapshot().items() if on}


def fake_scan(monkeypatch, apps=APPS):
    monkeypatch.setattr(scanner, "list_installed_apps", lambda: apps)


def fake_status(monkeypatch, temps):
    monkeypatch.setattr(
        scanner,
        "system_info",
        lambda: {
            "cpu_percent": 12.0,
            "ram_used_gb": 14.2,
            "ram_total_gb": 15.5,
            "ram_percent": 92.0,
            "disk_path": "C:\\",
            "disk_used_gb": 212.0,
            "disk_total_gb": 241.0,
            "disk_percent": 88.0,
            "battery": None,
        },
    )
    monkeypatch.setattr(scanner, "read_temperatures", lambda: temps)
    monkeypatch.setattr(
        scanner,
        "list_processes",
        lambda top=10: [
            scanner.ProcInfo(4, "System", 0.5, 4.0),
            scanner.ProcInfo(9, "firefox.exe", 7.0, 150.0),
        ],
    )


def test_new_scan_shows_candidates_and_saves_a_report(monkeypatch):
    fake_scan(monkeypatch)
    out = drive("new", "exit")
    assert "McAfee LiveSafe" in out
    assert "[red]Evil[/red]" in out  # shown literally, not parsed as markup
    assert "Report saved" in out
    assert len(reports.list_reports()) == 1


def test_resume_without_reports():
    assert "No saved reports" in drive("resume", "exit")


def test_resume_and_load_show_the_saved_report(monkeypatch):
    fake_scan(monkeypatch)
    drive("new", "exit")
    assert "McAfee LiveSafe" in drive("resume", "exit")
    assert "McAfee LiveSafe" in drive("load", "0", "exit")


def test_unsupported_platform_is_reported_not_crashed(monkeypatch):
    def boom():
        raise scanner.UnsupportedPlatform()

    monkeypatch.setattr(scanner, "list_installed_apps", boom)
    assert "Windows only" in drive("new", "exit")


def test_gaming_is_not_available_yet():
    assert "not available yet" in drive("gaming", "exit")


def test_language_choice_is_saved():
    drive("settings", "lang", "id", "back", "exit")
    assert config.get_lang() == "id"


def test_cancel_exits_cleanly():
    assert "Nothing was changed" in drive(None)


def test_status_screen_shows_meters_temperatures_and_processes(monkeypatch):
    temps = {"source": "lhm", "readings": [{"name": "CPU Package", "parent": "", "value": 61.0}]}
    fake_status(monkeypatch, temps)
    out = drive("status", "exit", perms=PermissionManager(ask=lambda _: "y"))
    assert "92%" in out
    assert "CPU Package" in out and "61°C" in out
    assert "firefox.exe" in out and "PROTECTED" in out
    assert "LibreHardwareMonitor" in out  # source note


def test_status_without_sensors_explains_how_to_get_temperature(monkeypatch):
    fake_status(monkeypatch, {"source": "none", "readings": []})
    out = drive("status", "exit", perms=PermissionManager(ask=lambda _: "y"))
    assert "No temperature sensor data" in out
    assert "download LibreHardwareMonitor" in out


def test_status_is_blocked_when_permission_is_refused(monkeypatch):
    fake_status(monkeypatch, {"source": "none", "readings": []})
    out = drive("status", "exit", perms=PermissionManager(ask=lambda _: "n"))
    assert "Permission denied" in out
    assert "firefox.exe" not in out


def test_permissions_are_flipped_from_one_list():
    perms = PermissionManager()
    drive(
        "settings", "perms", "yes", "process_control", "uninstall", "done", "back", "exit",
        perms=perms,
    )  # fmt: skip
    assert granted(perms) == DEFAULT_GRANTED | {Permission.PROCESS_CONTROL, Permission.UNINSTALL}


def test_flipping_twice_turns_it_off_again():
    perms = PermissionManager()
    drive(
        "settings", "perms", "yes", "process_control", "process_control", "done", "back", "exit",
        perms=perms,
    )  # fmt: skip
    assert granted(perms) == DEFAULT_GRANTED


def test_even_the_default_permission_can_be_switched_off():
    perms = PermissionManager()
    drive("settings", "perms", "yes", "read_apps", "done", "back", "exit", perms=perms)
    assert granted(perms) == set()


def test_reset_goes_back_to_defaults():
    perms = PermissionManager()
    drive(
        "settings", "perms", "yes", "uninstall", "read_apps", "reset", "done", "back", "exit",
        perms=perms,
    )  # fmt: skip
    assert granted(perms) == DEFAULT_GRANTED


def test_declining_the_change_prompt_changes_nothing():
    perms = PermissionManager()
    drive("settings", "perms", "no", "back", "exit", perms=perms)
    assert granted(perms) == DEFAULT_GRANTED
