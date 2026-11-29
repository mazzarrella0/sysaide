"""Terminal interface."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .core import analysis, audit, config, scanner
from .core.classifier import build_profile
from .core.permissions import Permission, PermissionManager
from .core.safety import Risk, is_protected_process
from .core.textutil import fmt_size, sanitize
from .i18n import detect_language, set_language, t


def _table(headers, rows) -> None:
    widths = (
        [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
        if rows
        else [len(h) for h in headers]
    )

    def line(r):
        return "  ".join(str(c).ljust(w) for c, w in zip(r, widths))

    print(line(headers))
    print("  ".join("-" * w for w in widths))
    for r in rows:
        print(line(r))


def _risk_label(r: Risk) -> str:
    return t(f"risk.{r.name.lower()}")


def cmd_apps(args, perms) -> int:
    if not perms.require(Permission.READ_APPS):
        print(t("perm.denied"))
        return 1
    apps = scanner.list_installed_apps()
    apps.sort(key=(lambda a: -a.size_mb) if args.sort == "size" else (lambda a: a.name.lower()))
    shown = apps[: args.limit] if args.limit else apps
    audit.log("scan_apps", count=len(apps))
    print(f"\n{t('apps.header', n=len(apps), shown=len(shown))}\n")
    if not shown:
        print(t("apps.none"))
        return 0
    _table(
        [t("col.name"), t("col.version"), t("col.publisher"), t("col.size")],
        [
            (
                sanitize(a.name)[:45],
                sanitize(a.version)[:15],
                sanitize(a.publisher)[:30],
                fmt_size(a.size_mb),
            )
            for a in shown
        ],
    )
    return 0


def cmd_processes(args, perms) -> int:
    if not perms.require(Permission.READ_SYSTEM):
        print(t("perm.denied"))
        return 1
    procs = scanner.list_processes(top=args.top)
    audit.log("scan_processes", count=len(procs))
    print(f"\n{t('proc.header')}\n")
    _table(
        [t("col.pid"), t("col.name"), t("col.cpu"), t("col.ram"), t("col.risk")],
        [
            (
                p.pid,
                sanitize(p.name)[:35],
                f"{p.cpu:.1f}",
                fmt_size(p.ram_mb),
                _risk_label(Risk.BLOCKED) if is_protected_process(p.name) else "-",
            )
            for p in procs
        ],
    )
    return 0


def cmd_status(args, perms) -> int:
    if not perms.require(Permission.READ_SYSTEM):
        print(t("perm.denied"))
        return 1
    s = scanner.system_info()
    audit.log("scan_status")
    print(f"\n{t('status.header')}\n")
    print(f"{t('status.cpu')}: {s['cpu_percent']:.0f}%")
    print(
        f"{t('status.ram')}: {s['ram_used_gb']:.1f}/{s['ram_total_gb']:.1f} GB ({s['ram_percent']:.0f}%)"
    )
    print(
        f"{t('status.disk', path=s['disk_path'])}: {s['disk_used_gb']:.0f}/{s['disk_total_gb']:.0f} GB ({s['disk_percent']:.0f}%)"
    )
    b = s["battery"]
    if b:
        state = t("status.battery_plugged") if b.power_plugged else t("status.battery_unplugged")
        print(f"{t('status.battery')}: {b.percent:.0f}% ({state})")
    temps = scanner.read_temperatures()
    if temps["readings"]:
        print(f"{t('status.temp_header')} ({t('status.temp_source.' + temps['source'])})")
        for r in temps["readings"]:
            print(f"  {sanitize(r['name'])}: {r['value']:.0f}°C")
        if temps["source"] == "zone":
            print(t("status.temp_hint"))
    else:
        print(t("status.temp_na"))
        print(t("status.temp_hint"))
    return 0


def cmd_profile(args, perms) -> int:
    if not perms.require(Permission.READ_APPS):
        print(t("perm.denied"))
        return 1
    apps = scanner.list_installed_apps()
    audit.log("profile", count=len(apps))
    print(f"\n{t('profile.header')}\n")
    prof = build_profile(apps)
    if not prof:
        print(t("profile.empty"))
        return 0
    total = sum(prof.values())
    for cat, n in prof.most_common():
        print(f"  {t('cat.' + cat):<30} {n:>3}  ({n * 100 // total}%)")
    top = [t("cat." + c) for c, _ in prof.most_common() if c not in ("system", "other")][:3]
    if top:
        print(f"\n{t('profile.summary', top=', '.join(top))}")
    return 0


def cmd_suggest(args, perms) -> int:
    if not perms.require(Permission.READ_APPS):
        print(t("perm.denied"))
        return 1
    rows = analysis.pick_candidates(analysis.evaluate(scanner.list_installed_apps()))
    audit.log("suggest", count=len(rows))
    print(f"\n{t('suggest.header')}\n")
    if not rows:
        print(t("suggest.none"))
    for r in rows:
        risk = t("risk." + r["risk"].lower())
        print(f"- {sanitize(r['name'])} [{fmt_size(r['size_mb'])}] ({t('col.risk')}: {risk})")
        print(f"    {t(r['reason'])}")
    print(f"\n{t('suggest.disclaimer')}")
    return 0


def cmd_permissions(args, perms) -> int:
    print(f"\n{t('perm.status.header')}\n")
    for p, on in perms.snapshot().items():
        print(f"  {t('perm.' + p.value):<35} {t('perm.status.on') if on else t('perm.status.off')}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sysaide", description="SysAide")
    p.add_argument("--lang", choices=("id", "en"), help="id | en")
    p.add_argument("--version", action="version", version=f"sysaide {__version__}")
    sub = p.add_subparsers(dest="cmd")
    a = sub.add_parser("apps")
    a.add_argument("--sort", choices=("size", "name"), default="size")
    a.add_argument("--limit", type=int, default=30)
    a.set_defaults(fn=cmd_apps)
    pr = sub.add_parser("processes")
    pr.add_argument("--top", type=int, default=15)
    pr.set_defaults(fn=cmd_processes)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser("profile").set_defaults(fn=cmd_profile)
    sub.add_parser("suggest").set_defaults(fn=cmd_suggest)
    sub.add_parser("permissions").set_defaults(fn=cmd_permissions)
    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    set_language(args.lang or config.get_lang() or detect_language())
    if args.cmd is None:
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            print(t("tty.required"))
            parser.print_usage()
            return 2
        from .ui import run

        return run(PermissionManager())
    print(t("hint.readonly"))
    try:
        return args.fn(args, PermissionManager())
    except scanner.UnsupportedPlatform:
        print(t("err.windows_only"))
        return 2
    except KeyboardInterrupt:
        return 130
