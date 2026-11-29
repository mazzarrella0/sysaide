"""Read-only scanners: installed apps (Windows registry), processes, system info, temperatures."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass


class UnsupportedPlatform(RuntimeError):
    pass


def _is_windows() -> bool:
    return sys.platform == "win32"


@dataclass
class App:
    name: str
    version: str = ""
    publisher: str = ""
    size_mb: float = 0.0
    install_location: str = ""


@dataclass
class ProcInfo:
    pid: int
    name: str
    cpu: float
    ram_mb: float


def _read_values(key) -> dict:
    import winreg

    values, i = {}, 0
    while True:
        try:
            name, val, _ = winreg.EnumValue(key, i)
        except OSError:
            return values
        values[name] = val
        i += 1


def list_installed_apps() -> list:
    if not _is_windows():
        raise UnsupportedPlatform()
    import winreg

    path = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    roots = [
        (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY),
        (winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY),
        (winreg.HKEY_CURRENT_USER, 0),
    ]
    apps, seen = [], set()
    for hive, flag in roots:
        try:
            root = winreg.OpenKey(hive, path, 0, winreg.KEY_READ | flag)
        except OSError:
            continue
        with root:
            for i in range(winreg.QueryInfoKey(root)[0]):
                try:
                    with winreg.OpenKey(root, winreg.EnumKey(root, i)) as sk:
                        v = _read_values(sk)
                except OSError:
                    continue
                name = str(v.get("DisplayName", "")).strip()
                if not name or v.get("SystemComponent") == 1 or v.get("ParentKeyName"):
                    continue
                ver = str(v.get("DisplayVersion", ""))
                if (name, ver) in seen:
                    continue
                seen.add((name, ver))
                size_kb = v.get("EstimatedSize", 0)
                apps.append(
                    App(
                        name=name,
                        version=ver,
                        publisher=str(v.get("Publisher", "")),
                        size_mb=(size_kb / 1024) if isinstance(size_kb, int) else 0.0,
                        install_location=str(v.get("InstallLocation", "")),
                    )
                )
    return apps


def list_processes(top: int = 15, interval: float = 0.5) -> list:
    import psutil

    procs = []
    for p in psutil.process_iter(["pid", "name"]):
        if p.pid == 0:  # "System Idle Process": its CPU% is idle time, not load
            continue
        try:
            p.cpu_percent(None)  # prime the counter
            procs.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    time.sleep(interval)
    ncpu = psutil.cpu_count() or 1
    out = []
    for p in procs:
        try:
            out.append(
                ProcInfo(
                    p.pid,
                    p.info.get("name") or "?",
                    p.cpu_percent(None) / ncpu,
                    p.memory_info().rss / 1048576,
                )
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    out.sort(key=lambda x: (x.cpu, x.ram_mb), reverse=True)
    return out[:top]


def system_info() -> dict:
    import psutil

    disk_path = (os.environ.get("SystemDrive", "C:") + "\\") if _is_windows() else "/"
    vm, du = psutil.virtual_memory(), psutil.disk_usage(disk_path)
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.5),
        "ram_used_gb": vm.used / 1024**3,
        "ram_total_gb": vm.total / 1024**3,
        "ram_percent": vm.percent,
        "disk_path": disk_path,
        "disk_used_gb": du.used / 1024**3,
        "disk_total_gb": du.total / 1024**3,
        "disk_percent": du.percent,
        "battery": psutil.sensors_battery(),
    }


# ---- temperatures -----------------------------------------------------------
# Windows exposes no reliable CPU temperature by itself. Order of preference:
#   1. psutil sensors (Linux/macOS)
#   2. LibreHardwareMonitor, if the user has it running (accurate)
#   3. Windows thermal zones (approximate: often a board sensor, not the CPU)
# PowerShell is only ever called with the FIXED scripts below. Never put untrusted text in them.

_LHM_SCRIPT = (
    "Get-CimInstance -Namespace root/LibreHardwareMonitor -ClassName Sensor"
    " -ErrorAction Stop | Where-Object { $_.SensorType -eq 'Temperature' }"
    " | Select-Object Name,Parent,Value | ConvertTo-Json -Compress"
)
_ZONE_SCRIPT = (
    "Get-CimInstance -ClassName Win32_PerfFormattedData_Counters_ThermalZoneInformation"
    " -ErrorAction Stop | Select-Object Name,Temperature | ConvertTo-Json -Compress"
)


def _ps_json(script: str, timeout: float = 8.0):
    """Run a fixed PowerShell script, return parsed JSON as a list, or None on any failure."""
    try:
        done = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if done.returncode != 0 or not done.stdout.strip():
            return None
        data = json.loads(done.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return data if isinstance(data, list) else [data]


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _plausible(celsius: float) -> bool:
    return 0 < celsius <= 125


def _psutil_readings() -> list:
    import psutil

    fn = getattr(psutil, "sensors_temperatures", None)
    out = []
    for chip, entries in ((fn() if fn else None) or {}).items():
        for e in entries:
            v = _to_float(e.current)
            if v is not None and _plausible(v):
                out.append({"name": f"{chip} {e.label}".strip(), "value": v})
    return out


def _lhm_readings() -> list:
    out = []
    for r in _ps_json(_LHM_SCRIPT) or []:
        if not isinstance(r, dict):
            continue
        v = _to_float(r.get("Value"))
        if v is None or not _plausible(v):
            continue
        out.append(
            {"name": str(r.get("Name") or "?"), "parent": str(r.get("Parent") or ""), "value": v}
        )
    out.sort(key=lambda r: ("cpu" not in (r["name"] + r["parent"]).lower(), -r["value"]))
    return out[:12]


def _zone_label(name: str) -> str:
    name = name.lstrip("\\")
    return name[4:] if name.startswith("_TZ.") else name


def _zone_readings() -> list:
    out = []
    for r in _ps_json(_ZONE_SCRIPT) or []:
        if not isinstance(r, dict):
            continue
        kelvin = _to_float(r.get("Temperature"))
        if kelvin is None or not _plausible(kelvin - 273.15):
            continue
        out.append({"name": _zone_label(str(r.get("Name") or "?")), "value": kelvin - 273.15})
    return out


def read_temperatures() -> dict:
    """Returns {"source": "psutil"|"lhm"|"zone"|"none", "readings": [{"name", "value"}, ...]}."""
    readings = _psutil_readings()
    if readings:
        return {"source": "psutil", "readings": readings}
    if _is_windows():
        readings = _lhm_readings()
        if readings:
            return {"source": "lhm", "readings": readings}
        readings = _zone_readings()
        if readings:
            return {"source": "zone", "readings": readings}
    return {"source": "none", "readings": []}
