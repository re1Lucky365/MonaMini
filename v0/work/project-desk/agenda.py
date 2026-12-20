"""Bounded Google Calendar reads for the hands-free Codex tool."""

import asyncio
import json
import re
from datetime import date, datetime, time, timedelta
from itertools import count
from pathlib import Path
from zoneinfo import ZoneInfo

CONFIG = Path.home() / ".config/mona-desk/calendar.json"
ZONE = ZoneInfo("Europe/London")
MAX_DAYS = 62
MAX_EVENTS = 100


def bounds(start, end):
    """Inclusive ISO dates from Codex, exclusive upper bound for Google."""
    if not all(
        isinstance(d, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)
        for d in (start, end)
    ):
        raise ValueError("Expected ISO dates")
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if not 0 <= (last - first).days < MAX_DAYS:
        raise ValueError("Invalid calendar range")
    return (
        datetime.combine(first, time.min, ZONE),
        datetime.combine(last + timedelta(days=1), time.min, ZONE),
    )


def when(value):
    if len(value) == 10:
        return datetime.combine(datetime.fromisoformat(value).date(), time.min, ZONE)
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("No event timezone")
    return stamp.astimezone(ZONE)


def allow_private_titles():
    """Opt in per device. Missing, malformed or unreadable settings stay private."""
    try:
        return (
            json.loads(CONFIG.read_text(encoding="utf-8")).get("speak_private_titles")
            is True
        )
    except (OSError, ValueError, AttributeError):
        return False


def title(event, private_titles=False):
    if not private_titles and event.get("visibility") in ("private", "confidential"):
        return "Private event"
    raw = event.get("summary") or event.get("display_title") or "Busy"
    clean = re.sub(r"https?://\S+|\S+@\S+|[\x00-\x1f<>]", " ", raw)
    clean = " ".join(clean.split()) or "Busy"
    return clean if len(clean) <= 100 else clean[:100].rsplit(" ", 1)[0] + "…"


def summary(events, lo, hi, partial, *, private_titles=False):
    """Keep only scheduling facts. Never pass descriptions, guests or IDs to Codex."""
    rows = {}
    for e in events:
        if not isinstance(e, dict):
            partial = True
            continue
        if (
            e.get("status") == "cancelled"
            or e.get("my_response_status") == "declined"
            or e.get("event_type") in ("workingLocation", "working_location")
        ):
            continue
        try:
            start, end = when(e["start"]), when(e["end"])
            name = title(e, private_titles)
        except (TypeError, KeyError, ValueError, OverflowError):
            partial = True
            continue
        if start >= hi or end <= lo:
            continue
        uid = e.get("i_cal_uid") or e.get("id") or name.casefold()
        key = (start, str(uid))
        all_day = len(e["start"]) == 10
        rows.setdefault(
            key,
            {
                "title": name,
                "start": start.date().isoformat()
                if all_day
                else start.isoformat(timespec="minutes"),
                "end_exclusive": end.date().isoformat()
                if all_day
                else end.isoformat(timespec="minutes"),
                "all_day": all_day,
                "busy": e.get("transparency") != "transparent",
            },
        )
    return {
        "timezone": ZONE.key,
        "partial": partial or len(rows) > MAX_EVENTS,
        "events": [rows[key] for key in sorted(rows)[:MAX_EVENTS]],
    }


async def day_events(client, ids, calendars, lo, hi):
    # One consumer owns stdout. Issue requests together and match replies
    # by id, including page tokens specific to each calendar.
    events = []
    partial = False
    queue = [
        {
            "calendar_id": c["id"],
            "timezone_str": ZONE.key,
            "time_min": lo.isoformat(),
            "time_max": hi.isoformat(),
            "max_results": 100,
        }
        for c in calendars
    ]
    for _ in range(10):
        pending = {}
        for args in queue:
            n = next(ids)
            pending[n] = args
            await client.send(
                "mcpServer/tool/call",
                n,
                threadId=client.thread,
                server="codex_apps",
                tool="google_calendar.search_events",
                arguments=args,
            )
        queue = []
        async for response in client.receive():
            args = pending.pop(response.get("id"), None)
            if args is None:
                continue
            result = response.get("result") or {}
            data = result.get("structuredContent") or {}
            if result.get("isError") or not isinstance(data.get("events"), list):
                partial = True
            else:
                events.extend(data["events"])
                if data.get("next_page_token"):
                    queue.append(dict(args, next_page_token=data["next_page_token"]))
            if not pending:
                break
        if pending:
            return events, True
        if not queue:
            return events, partial
    return events, True


async def lookup(client, start, end):
    """Only list the configured calendars and search by time bounds."""
    lo, hi = bounds(start, end)
    ids = count(10)
    async with asyncio.timeout(22):
        await client.prepare(counts=True)
        if not client.thread:
            raise RuntimeError("Calendar unavailable")
        calendars = []
        args = {"max_results": 100}
        for _ in range(10):
            n = next(ids)
            await client.send(
                "mcpServer/tool/call",
                n,
                threadId=client.thread,
                server="codex_apps",
                tool="google_calendar.list_calendars",
                arguments=args,
            )
            r = await client.result(n)
            data = r.get("structuredContent") or {}
            if r.get("isError") or not isinstance(data.get("calendars"), list):
                raise ValueError("Calendar unavailable")
            calendars.extend(data["calendars"])
            if not data.get("next_page_token"):
                break
            args = dict(args, next_page_token=data["next_page_token"])
        else:
            raise ValueError("Too many pages")
        selected = sorted(
            (
                c
                for c in calendars
                if c.get("primary") or (c.get("selected") and not c.get("hidden"))
            ),
            key=lambda c: not c.get("primary"),
        )
        if not selected or not selected[0].get("primary"):
            raise RuntimeError("Missing primary calendar")
        events, partial = await day_events(client, ids, selected, lo, hi)
        return summary(events, lo, hi, partial, private_titles=allow_private_titles())
