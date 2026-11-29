"""Interactive menu. Rich draws the screen, questionary handles arrow-key choices."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from typing import Optional

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from . import __version__
from .core import analysis, audit, config, reports, scanner
from .core.permissions import Permission, PermissionManager
from .core.safety import is_protected_process
from .core.textutil import fmt_size, sanitize
from .i18n import SUPPORTED, set_language, t

Chooser = Callable[..., Optional[str]]  # noqa: UP045 (evaluated at runtime, py3.9)

_RISK_STYLE = {"LOW": "green", "MEDIUM": "cyan", "HIGH": "yellow", "BLOCKED": "red"}


def questionary_chooser(title: str, items: list, default: str | None = None) -> str | None:
    import questionary

    choices = [questionary.Choice(title=label, value=value) for value, label in items]
    return questionary.select(
        title, choices=choices, qmark="", pointer="❯", instruction=" ", default=default
    ).ask()


def _level_style(pct: float) -> str:
    return "green" if pct < 70 else "yellow" if pct < 90 else "red"


def _meter(pct: float) -> Text:
    filled = max(0, min(10, round(pct / 10)))
    return Text("█" * filled + "░" * (10 - filled) + f" {pct:.0f}%", style=_level_style(pct))


def _wait_for_enter() -> None:
    try:
        input(t("menu.press_enter"))
    except EOFError:
        pass


def _when(report: dict) -> str:
    return report["created_at"].replace("T", " ") or "?"


class App:
    def __init__(
        self,
        perms: PermissionManager,
        console: Console | None = None,
        choose: Chooser = questionary_chooser,
        wait: Callable[[], None] = _wait_for_enter,
    ):
        self.perms = perms
        self.console = console or Console()
        self.choose = choose
        self.wait = wait

    def say(self, msg: str, style: str = "") -> None:
        # Text() so that app names like "[red]x" are shown literally, never parsed as markup.
        self.console.print(Text(msg, style=style))

    def loop(self) -> None:
        handlers = {
            "new": self.new_scan,
            "resume": self.resume,
            "load": self.load,
            "status": self.status,
            "gaming": self.gaming,
            "settings": self.settings,
        }
        while True:
            self.banner()
            choice = self.choose(t("menu.pick"), self.main_items())
            if choice in (None, "exit"):
                return
            try:
                handlers[choice]()
            except KeyboardInterrupt:
                raise
            except Exception as e:  # keep the menu alive; details go to the audit log
                audit.log("ui_error", err=type(e).__name__)
                self.say(t("err.unexpected", err=sanitize(e)), "red")
                self.wait()

    def banner(self) -> None:
        self.console.clear()
        title = Text.assemble(("SysAide", "bold cyan"), (f"  v{__version__}", "dim"))
        body = Text.assemble(title, "\n", (t("menu.tagline"), "dim"))
        self.console.print(Panel(body, box=box.ROUNDED, padding=(0, 2)))
        self.say(t("menu.hint"), "dim")
        self.console.print()

    def main_items(self) -> list:
        def entry(value: str) -> tuple:
            return value, f"{t('menu.' + value):<22}{t('menu.' + value + '.desc')}"

        return [
            entry("new"),
            entry("resume"),
            entry("load"),
            entry("status"),
            entry("gaming"),
            entry("settings"),
            ("exit", t("menu.exit")),
        ]

    # ---- scan & reports -------------------------------------------------

    def new_scan(self) -> None:
        self.console.print()
        self.console.print(Panel(Text(t("scan.intro")), title=t("menu.new"), box=box.ROUNDED))
        if not self.perms.require(Permission.READ_APPS):
            self.say(t("perm.denied"))
            return self.wait()
        try:
            with self.console.status(t("scan.reading")):
                apps = scanner.list_installed_apps()
        except scanner.UnsupportedPlatform:
            self.say(t("err.windows_only"))
            return self.wait()
        audit.log("scan_apps", count=len(apps))
        report = analysis.build_report(apps)
        self.say(t("scan.done", n=len(apps)), "green")
        self.show_report(report)
        try:
            path = reports.save(report)
            self.say(t("scan.saved", path=path), "green")
        except OSError as e:
            self.say(t("scan.save_failed", err=sanitize(e)), "red")
        self.wait()

    def show_report(self, report: dict) -> None:
        rows = report["apps"]
        self.console.print()
        self.say(t("report.header", date=_when(report)), "bold")

        self.console.print()
        self.say(t("profile.header"), "bold cyan")
        profile = analysis.profile_of(rows)
        if not profile:
            self.say(t("profile.empty"))
        else:
            total = sum(profile.values())
            table = Table(box=None, show_header=False, padding=(0, 2))
            for cat, n in profile.most_common():
                bar = "█" * max(1, round(n * 20 / total))
                table.add_row(Text(t(f"cat.{cat}")), Text(str(n)), Text(bar, style="cyan"))
            self.console.print(table)

        self.console.print()
        self.say(t("suggest.header"), "bold cyan")
        candidates = analysis.pick_candidates(rows)
        if not candidates:
            self.say(t("suggest.none"))
        else:
            table = Table(box=box.SIMPLE_HEAD)
            table.add_column(t("col.name"), overflow="fold")
            table.add_column(t("col.size"), justify="right")
            table.add_column(t("col.risk"))
            table.add_column(t("col.reason"), overflow="fold")
            for r in candidates:
                risk = Text(t(f"risk.{r['risk'].lower()}"), style=_RISK_STYLE[r["risk"]])
                table.add_row(
                    Text(sanitize(r["name"])),
                    Text(fmt_size(r["size_mb"])),
                    risk,
                    Text(t(r["reason"])),
                )
            self.console.print(table)
        self.say(t("suggest.disclaimer"), "dim")
        self.say(t("report.next"), "dim")

    def resume(self) -> None:
        found = reports.list_reports(limit=1)
        if not found:
            self.say(t("report.no_reports"))
            return self.wait()
        self.show_report(found[0][1])
        self.wait()

    def load(self) -> None:
        found = reports.list_reports()
        if not found:
            self.say(t("report.no_reports"))
            return self.wait()
        items = [
            (
                str(i),
                t(
                    "report.item",
                    date=_when(rep),
                    n=len(rep["apps"]),
                    c=len(analysis.pick_candidates(rep["apps"])),
                ),
            )
            for i, (_, rep) in enumerate(found)
        ]
        items.append(("back", t("menu.back")))
        pick = self.choose(t("report.pick"), items)
        if pick in (None, "back"):
            return
        self.show_report(found[int(pick)][1])
        self.wait()

    # ---- other screens ---------------------------------------------------

    def status(self) -> None:
        if not self.perms.require(Permission.READ_SYSTEM):
            self.say(t("perm.denied"))
            return self.wait()
        with self.console.status(t("status.reading")):
            info = scanner.system_info()
            temps = scanner.read_temperatures()
            procs = scanner.list_processes(top=10)
        audit.log("scan_status")
        audit.log("scan_processes", count=len(procs))

        self.console.print()
        self.say(t("status.header"), "bold cyan")
        table = Table(box=None, show_header=False, padding=(0, 2))
        table.add_row(Text(t("status.cpu")), _meter(info["cpu_percent"]), Text(""))
        table.add_row(
            Text(t("status.ram")),
            _meter(info["ram_percent"]),
            Text(f"{info['ram_used_gb']:.1f}/{info['ram_total_gb']:.1f} GB"),
        )
        table.add_row(
            Text(t("status.disk", path=info["disk_path"])),
            _meter(info["disk_percent"]),
            Text(f"{info['disk_used_gb']:.0f}/{info['disk_total_gb']:.0f} GB"),
        )
        b = info["battery"]
        if b:
            state = (
                t("status.battery_plugged") if b.power_plugged else t("status.battery_unplugged")
            )
            table.add_row(Text(t("status.battery")), Text(f"{b.percent:.0f}% ({state})"), Text(""))
        self.console.print(table)

        self.console.print()
        self.say(t("status.temp_header"), "bold cyan")
        if temps["readings"]:
            table = Table(box=None, show_header=False, padding=(0, 2))
            for r in temps["readings"]:
                v = r["value"]
                style = "green" if v < 70 else "yellow" if v < 85 else "red"
                table.add_row(Text(sanitize(r["name"])), Text(f"{v:.0f}°C", style=style))
            self.console.print(table)
            self.say(t("status.temp_source." + temps["source"]), "dim")
        else:
            self.say(t("status.temp_na"))
        if temps["source"] in ("zone", "none"):
            self.say(t("status.temp_hint"), "dim")

        self.console.print()
        self.say(t("proc.header"), "bold cyan")
        table = Table(box=box.SIMPLE_HEAD)
        table.add_column(t("col.pid"), justify="right")
        table.add_column(t("col.name"), overflow="fold")
        table.add_column(t("col.cpu"), justify="right")
        table.add_column(t("col.ram"), justify="right")
        table.add_column(t("col.risk"))
        for p in procs:
            risk = (
                Text(t("risk.blocked"), style="red")
                if is_protected_process(p.name)
                else Text("-", style="dim")
            )
            table.add_row(
                Text(str(p.pid)),
                Text(sanitize(p.name)),
                Text(f"{p.cpu:.1f}"),
                Text(fmt_size(p.ram_mb)),
                risk,
            )
        self.console.print(table)
        self.wait()

    def gaming(self) -> None:
        self.say(t("gaming.soon"))
        self.wait()

    def settings(self) -> None:
        while True:
            pick = self.choose(
                t("settings.header"),
                [
                    ("lang", t("settings.language")),
                    ("perms", t("settings.permissions")),
                    ("log", t("settings.log")),
                    ("paths", t("settings.paths")),
                    ("back", t("menu.back")),
                ],
            )
            if pick in (None, "back"):
                return
            if pick == "lang":
                self.pick_language()
            elif pick == "perms":
                self.show_permissions()
                answer = self.choose(
                    t("settings.permissions.modify"),
                    [
                        ("yes", t("settings.permissions.modify.yes")),
                        ("no", t("settings.permissions.modify.no")),
                    ],
                )
                if answer == "yes":
                    self.toggle_permissions()
            elif pick == "log":
                self.show_log()
                self.wait()
            elif pick == "paths":
                self.say(t("settings.data_dir", path=audit.LOG_DIR))
                self.say(t("settings.reports_dir", path=reports.report_dir()))
                self.wait()

    def show_permissions(self) -> None:
        self.console.print()
        for perm, on in self.perms.snapshot().items():
            label = t(f"perm.{perm.value}")
            state = t("perm.status.on") if on else t("perm.status.off")
            self.say(f"  {label:<35} {state}", "green" if on else "dim")
        self.console.print()

    def _perm_row(self, perm: Permission) -> str:
        on = self.perms.has(perm)
        state = t("perm.status.on") if on else t("perm.status.off")
        return f"{'[x]' if on else '[ ]'} {t('perm.' + perm.value):<34} {state}"

    def toggle_permissions(self) -> None:
        """One list. Enter flips the highlighted permission. 'Done' goes back to Settings."""
        cursor = None
        while True:
            items = [(p.value, self._perm_row(p)) for p in Permission]
            items += [("reset", t("perm.toggle.reset")), ("done", t("perm.toggle.done_item"))]
            pick = self.choose(t("perm.toggle.prompt"), items, default=cursor)
            if pick in (None, "done"):
                break
            if pick == "reset":
                self.perms.reset()
            else:
                self.perms.toggle(Permission(pick))
            cursor = pick
        self.say(t("perm.toggle.finished"), "dim")

    def pick_language(self) -> None:
        items = [(code, t(f"lang.{code}")) for code in SUPPORTED] + [("back", t("menu.back"))]
        code = self.choose(t("settings.language.pick"), items)
        if code in (None, "back"):
            return
        set_language(code)
        config.set_lang(code)
        self.say(t("settings.language.saved"), "green")

    def show_log(self) -> None:
        try:
            with open(audit.LOG_FILE, encoding="utf-8", errors="replace") as f:
                lines = list(deque(f, maxlen=15))
        except OSError:
            lines = []
        if not lines:
            self.say(t("settings.log.empty"))
        for line in lines:
            self.say(sanitize(line.strip()), "dim")


def run(
    perms: PermissionManager | None = None,
    console: Console | None = None,
    choose: Chooser = questionary_chooser,
    wait: Callable[[], None] = _wait_for_enter,
) -> int:
    app = App(perms or PermissionManager(), console, choose, wait)
    try:
        app.loop()
    except KeyboardInterrupt:
        pass
    app.say(t("menu.bye"))
    return 0
