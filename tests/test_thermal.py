import psutil

from sysaide.core import scanner


def setup(monkeypatch, *, windows=True, psutil_data=None, ps=None):
    monkeypatch.setattr(psutil, "sensors_temperatures", lambda: psutil_data or {}, raising=False)
    monkeypatch.setattr(scanner, "_is_windows", lambda: windows)

    def fake(script, timeout=8.0):
        if ps is None:
            raise AssertionError("PowerShell must not run here")
        return ps(script)

    monkeypatch.setattr(scanner, "_ps_json", fake)


def test_librehardwaremonitor_is_preferred_and_cpu_comes_first(monkeypatch):
    rows = [
        {"Name": "GPU Core", "Parent": "/gpu-nvidia/0", "Value": 50.0},
        {"Name": "CPU Package", "Parent": "/intelcpu/0", "Value": 61.5},
        {"Name": "Broken", "Parent": "x", "Value": None},
        {"Name": "Impossible", "Parent": "x", "Value": 900},
    ]
    setup(monkeypatch, ps=lambda script: rows if "LibreHardwareMonitor" in script else None)
    result = scanner.read_temperatures()
    names = [r["name"] for r in result["readings"]]
    assert result["source"] == "lhm"
    assert names == ["CPU Package", "GPU Core"]


def test_thermal_zone_fallback_converts_kelvin_and_drops_junk(monkeypatch):
    zones = [
        {"Name": "\\_TZ.TZ00", "Temperature": 323},
        {"Name": "\\_TZ.TZ01", "Temperature": 0},
    ]
    setup(monkeypatch, ps=lambda script: None if "LibreHardwareMonitor" in script else zones)
    result = scanner.read_temperatures()
    assert result["source"] == "zone"
    assert [r["name"] for r in result["readings"]] == ["TZ00"]
    assert round(result["readings"][0]["value"]) == 50


def test_nothing_available(monkeypatch):
    setup(monkeypatch, ps=lambda script: None)
    assert scanner.read_temperatures() == {"source": "none", "readings": []}


def test_powershell_is_never_run_off_windows(monkeypatch):
    setup(monkeypatch, windows=False)
    assert scanner.read_temperatures()["source"] == "none"


def test_psutil_sensors_win_when_present(monkeypatch):
    class Entry:
        label = "Core 0"
        current = 55.0

    setup(monkeypatch, psutil_data={"coretemp": [Entry()]})
    result = scanner.read_temperatures()
    assert result["source"] == "psutil"
    assert result["readings"][0]["name"] == "coretemp Core 0"
