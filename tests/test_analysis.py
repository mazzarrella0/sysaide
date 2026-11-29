from sysaide.core import analysis
from sysaide.core.scanner import App


def names(rows):
    return [r["name"] for r in rows]


def test_known_bloat_is_a_candidate():
    rows = analysis.evaluate([App("McAfee LiveSafe", "1", "McAfee", 900)])
    assert names(analysis.pick_candidates(rows)) == ["McAfee LiveSafe"]


def test_large_dev_tools_are_not_flagged_for_size_alone():
    rows = analysis.evaluate(
        [
            App("Docker Desktop", "4", "Docker Inc.", 3400),
            App("SomeEmulator", "5", "Vendor", 2000),
        ]
    )
    assert names(analysis.pick_candidates(rows)) == ["SomeEmulator"]


def test_protected_and_vendor_apps_are_never_candidates():
    rows = analysis.evaluate(
        [
            App(
                "Microsoft Windows Desktop Runtime - 8.0.23 (x64)",
                "8",
                "Microsoft Corporation",
                2000,
            ),
            App("Dell Core Services", "1", "Dell, Inc.", 2000),
        ]
    )
    assert analysis.pick_candidates(rows) == []
