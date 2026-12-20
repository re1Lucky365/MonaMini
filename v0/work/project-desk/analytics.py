"""Read-only PostHog snapshots. Each project uses its own hog CLI directory."""

import asyncio
import json
import os
import re
import tempfile
from contextlib import suppress
from pathlib import Path

ROOT = Path.home() / ".config/mona-desk/posthog-projects"
HOSTS = ("https://eu.posthog.com", "https://us.posthog.com")
# One aggregate query. Twelve two-hour buckets, oldest first. Never fetch event
# properties, email addresses or individual visitors for the LCD.
BUCKETS = [
    f"countIf(timestamp >= now() - INTERVAL {h} HOUR AND timestamp < now() - INTERVAL {h - 2} HOUR)"
    for h in range(24, 0, -2)
]
QUERY = (
    "SELECT count(), uniq(person_id), countIf(event = '$pageview'), "
    + ", ".join(BUCKETS)
    + " FROM events WHERE timestamp >= now() - INTERVAL 24 HOUR AND timestamp < now()"
)


def projects(root):
    # Keep one entry per project and use the newest approval.
    folders = {}
    for path in sorted(root.glob("*/posthog.json")):
        try:
            if path.is_symlink() or path.parent.is_symlink():
                continue
            config = json.loads(path.read_text())
            host, pid = config["host"], int(config["projectId"])
            if host in HOSTS and pid > 0:
                old = folders.get((host, pid))
                if (
                    old is None
                    or path.stat().st_mtime_ns > (old / "posthog.json").stat().st_mtime_ns
                ):
                    folders[host, pid] = path.parent
        except (KeyError, ValueError, TypeError, OSError):
            continue
    return list(folders.values())


async def hog(path, *args, timeout=25):
    # A separate CLI store lets two device approvals be outstanding without
    # one overwriting the other. Also support existing, user-wide hog logins.
    env = os.environ.copy()
    if "--region" in args or (path / "hog").is_dir():
        env["XDG_CONFIG_HOME"] = str(path)
    proc = await asyncio.create_subprocess_exec(
        "hog",
        "--no-telemetry",
        "-o",
        "json",
        *args,
        cwd=path,
        env=env,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    try:
        raw, _ = await asyncio.wait_for(proc.communicate(), timeout)
    finally:
        if proc.returncode is None:
            with suppress(ProcessLookupError):
                proc.kill()
            await proc.wait()
    if proc.returncode and not (proc.returncode == 3 and "--region" in args):
        raise OSError("PostHog command failed")
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise TypeError("Unexpected response")
    return payload


class Dashboard:
    def __init__(self, root=ROOT):
        self.root = root
        self.folders = []
        self.index = self.region = 0
        self.name = self.message = self.code = ""
        self.data = None
        self.adding = False
        self.job = None

    def close(self):
        if self.job:
            self.job.cancel()
            self.job = None
        self.code = self.message = ""
        self.data = None
        self.adding = False

    def select(self, step, schedule, repaint):
        self.close()
        self.folders = projects(self.root)
        if not self.folders:
            self.adding = True
            return
        self.index = (self.index + step) % len(self.folders)
        self.name = ""
        self.message = "Loading activity…"
        self.job = schedule(self.load(self.folders[self.index], repaint))

    async def load(self, path, repaint):
        try:
            status = await hog(path, "auth", "status")
            if not status.get("authenticated"):
                self.message = "Press Undo to sign in again"
                return
            self.name = str(status.get("projectName") or status["projectId"])[:90]
            repaint()
            response = await hog(path, "query", "run", QUERY)
            row = tuple(map(int, response["rows"][0]))
            if len(row) != 15 or min(row) < 0:
                raise ValueError("Invalid aggregate")
            self.data = row
            self.message = ""
        except (OSError, ValueError, TypeError, KeyError, IndexError):
            self.message = "Can’t load activity · ↵ to retry"
        finally:
            repaint()

    async def link(self, repaint):
        path = None
        self.message = "Getting a code…"
        self.code = ""
        repaint()
        try:
            self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
            path = Path(tempfile.mkdtemp(prefix="account-", dir=self.root))
            region = ("eu", "us")[self.region]
            login = await hog(path, "auth", "login", "--region", region, "--read-only")
            if login["host"] != HOSTS[self.region] or not re.fullmatch(
                "[A-Z0-9]{4}-[A-Z0-9]{4}", login["code"]
            ):
                raise ValueError("Invalid login")
            self.code, self.message = login["code"], "Approve the code in your browser"
            repaint()
            await hog(path, "auth", "login", "--wait", timeout=1810)
            # Keep only the latest approval per project, even on a re-login.
            self.folders = projects(self.root)
            self.index = self.folders.index(path) if path in self.folders else 0
            self.adding = False
            self.name = self.code = ""
            self.message = "Loading activity…"
            await self.load(self.folders[self.index], repaint)
        except (OSError, ValueError, TypeError, KeyError, IndexError):
            self.message = "Sign-in failed · ↵ to retry"
        finally:
            self.code = ""
            if path is not None:
                with suppress(OSError):
                    path.rmdir()  # Only remove an empty, abandoned login.
            repaint()
