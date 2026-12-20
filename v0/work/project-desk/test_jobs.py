"""Exercise both home styles and the read-only schedules page without contacting a service."""

import asyncio
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import jobs
import prefs
from desk import BACK, DOWN, ENTER, KEYS, LEFT, RIGHT, UP, Desk


async def run():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "config").mkdir()
        (root / "status").mkdir()
        row = {"unit": "example-job", "name": "Weekly report", "schedule": "Tue"}
        (root / "config/index.json").write_text(
            json.dumps({"jobs": [row, dict(row, unit="../other")]})
        )
        (root / "status/example-job.json").write_text(
            json.dumps(
                {"at": "2026-11-02", "state": "Review", "summary": "Draft ready"}
            )
        )
        with (
            patch.object(jobs, "TASKS", root),
            patch.object(jobs, "CONFIG", root),
            patch.object(jobs, "unit", return_value={"ActiveState": "active"}),
        ):
            # A new install has no built-in personal timers.
            (root / "config/index.json").rename(root / "saved.json")
            assert jobs.inventory() == []
            (root / "saved.json").rename(root / "config/index.json")
            loaded = jobs.inventory()
            assert len(loaded) == 1 and loaded[-1].name == "Weekly report"
            assert loaded[-1].lines[-1] == "Draft ready"
        s = Desk(server=Mock(), settings=prefs.Settings(Path(tmp) / "settings.json"))
        s.voice = Mock(pending=False)
        s.paint = Mock()
        s.connected = True
        s.t.insert("still here")

        def hit(*keys):
            for k in keys:
                code = next(x for x, y in KEYS.items() if k == y)
                for level in (1, 2, 0):
                    s.key(code, level)
                assert s.frame().size == (480, 320)

        data = [
            jobs.Job(
                "Run " + str(i),
                host,
                "Daily",
                "Active",
                ("A long event title " * 6,) * 5,
            )
            for i, host in enumerate(["Mona", "Mona", "Mac", "Cloud", "Cloud"])
        ]
        with patch.object(jobs, "inventory", return_value=data):
            hit(LEFT)
            assert s.app == 5
            for style in (True, False):
                s.settings.carousel = style
                assert s.frame().size == (480, 320)
            hit(ENTER)
            await asyncio.gather(*s.tasks)
            assert s.mode == "jobs" and len(s.jobs.rows) == 5
            hit(UP, ENTER, DOWN)
            assert s.jobs.index == 4 and s.jobs.offset > 0
            await asyncio.gather(*s.tasks)
            hit(BACK, RIGHT)
            assert len(s.jobs.rows) == 2 and s.jobs.index == 0
            hit(RIGHT)
            assert s.jobs.rows[0].host == "Mac"
            hit(RIGHT)
            assert s.jobs.rows[0].host == "Cloud"
            s.jobs.update([])
            hit(DOWN, ENTER, LEFT, BACK, RIGHT)
            assert s.mode == "apps" and s.app == 0 and not s.held
            assert "".join(s.t.draft) == "still here"
        print("PASS  Alarm launcher, filters, details, scroll, empty state and draft")


if __name__ == "__main__":
    asyncio.run(run())
