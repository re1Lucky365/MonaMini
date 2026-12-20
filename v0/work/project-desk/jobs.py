"""Read-only Desk view. No credentials, scripts, or task prompts on the LCD."""

import json
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

HOME = Path.home()
CONFIG = HOME / ".config/mona-desk"
TASKS = HOME / ".local/share/mona-jobs"
FILTERS = ("All", "Mona", "Mac", "Cloud")


@dataclass(frozen=True)
class Job:
    name: str
    host: str
    schedule: str
    state: str
    lines: tuple[str, ...] = ()


def stamp(s):
    try:
        return datetime.fromisoformat(s).astimezone().strftime("%d %b · %H:%M")
    except (TypeError, ValueError):
        return "Unknown"


def load(path):
    try:
        if path.is_symlink() or path.stat().st_size > 131072:
            return {}
        d = json.loads(path.read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def unit(name):
    try:
        r = subprocess.run(
            [
                "systemctl",
                "--user",
                "show",
                name,
                "-p",
                "ActiveState,Result,LastTriggerUSec,NextElapseUSecRealtime",
            ],
            text=True,
            capture_output=True,
            check=True,
            timeout=1.5,
        )
        return dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line)
    except (OSError, subprocess.SubprocessError):
        return {}


def timing(s):
    try:
        return datetime.strptime(s.rsplit(" ", 1)[0], "%a %Y-%m-%d %H:%M:%S").strftime(
            "%d %b · %H:%M"
        )
    except (ValueError, AttributeError):
        return "Unknown"


def local(slug, title, schedule):
    timer = unit(slug + ".timer")
    service = unit(slug + ".service")
    running = service.get("ActiveState") in ("activating", "active")
    state = (
        "Active"
        if timer.get("ActiveState") == "active"
        else "Off"
        if timer
        else "Unknown"
    )
    details = ["Next   " + timing(timer.get("NextElapseUSecRealtime"))]
    if running:
        state = "Running"
    elif service.get("Result") not in ("success", None):
        state = "Failed"
    d = load(TASKS / "status" / (slug + ".json"))
    if d.get("at"):
        last = d.get("state")
        if state == "Active" and last in ("Review", "Failed", "Running"):
            state = "Failed" if last == "Failed" else "Review"
        details.append(f"{last}   {stamp(d['at'])}")
        details.extend(str(d.get("summary", ""))[:3000].splitlines())
    else:
        details.append("Waiting for the first scheduled run.")
    return Job(title, "Mona", schedule, state, tuple(details))


def inventory():
    items = []
    for row in load(TASKS / "config/index.json").get("jobs", []):
        if not isinstance(row, dict) or not all(
            isinstance(row.get(k), str) for k in ("unit", "name", "schedule")
        ):
            continue
        slug = row["unit"]
        if slug.isascii() and slug.replace("-", "").isalnum() and slug[0].isalnum():
            items.append(local(slug, row["name"], row["schedule"]))
    external = []
    for host in ("Mac", "Cloud"):
        info = load(CONFIG / (host.lower() + "-index.json"))
        for row in info.get("jobs", []):
            if not isinstance(row, dict) or not all(
                isinstance(row.get(k), str) for k in ("state", "schedule", "name")
            ):
                continue
            external.append(
                Job(
                    row["name"],
                    host,
                    row["schedule"],
                    row["state"],
                    (
                        "Last sync   " + stamp(info.get("checked")),
                        "Runs on your Mac."
                        if host == "Mac"
                        else "ChatGPT schedule snapshot.",
                        "Times follow your Mac."
                        if host == "Mac"
                        else "Status as of last sync.",
                    ),
                )
            )
    return items + sorted(
        external,
        key=lambda j: ({"Active": 0, "Paused": 1}.get(j.state, 2), j.host, j.name),
    )


class Page:
    def __init__(self):
        self.all = []
        self.group = self.index = self.offset = 0
        self.detail = False
        self.due = 0
        self.busy = False

    @property
    def rows(self):
        return [j for j in self.all if self.group == 0 or j.host == FILTERS[self.group]]

    def update(self, items):
        old = self.rows
        active = old[self.index] if old and self.index < len(old) else None
        self.all = items
        self.index = next(
            (
                i
                for i, j in enumerate(self.rows)
                if active and (j.host, j.name) == (active.host, active.name)
            ),
            0,
        )
        if not self.rows:
            self.detail = False

    def move(self, n):
        if not self.rows:
            return
        if self.detail:
            self.offset = max(0, self.offset + n)
        else:
            self.index = (self.index + n) % len(self.rows)

    def switch(self, n):
        self.group = (self.group + n) % len(FILTERS)
        self.detail = False
        self.index = self.offset = 0

    def ready(self):
        return not self.busy and time.monotonic() >= self.due
