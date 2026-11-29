# Changelog

## 0.3.0
- Status & Processes is now a proper screen: usage meters, temperatures, top processes.
- Temperature: system sensors if present, else LibreHardwareMonitor (if running), else Windows thermal zones (approximate, labelled as such).
- Settings > Active permissions: shows the list, then one list where Enter flips each permission on/off, with "Reset all to default" and "Done".
- Fixed: "System Idle Process" no longer tops the process list.

## 0.2.0
- Interactive menu: run `sysaide` with no arguments (New Scan, Resume, Load Report, Status & Processes, Settings).
- Scan reports are saved as JSON in `~/.sysaide/reports/` and validated on load.
- Language choice is remembered (`~/.sysaide/config.json`). Permissions are still never saved.
- Safety: .NET / Windows Desktop Runtime / ASP.NET components are now protected.
- Large dev tools, browsers and similar are no longer suggested just for being big.
- Terminal output of scanned names is sanitized (no escape-sequence injection).

## 0.1.0
- CLI (ID/EN): `apps`, `processes`, `status`, `profile`, `suggest`, `permissions`.
- Session-only permission system, hardcoded safety layer, audit log.
- Read-only. No uninstall or process control yet.
