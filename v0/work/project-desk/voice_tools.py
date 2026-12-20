"""Read-only tools for one ephemeral voice conversation. Never proxy arbitrary MCP calls."""

import asyncio
import json
from pathlib import Path

import agenda
import analytics
import connected_reads
import inboxes


def spec(name, description, **fields):
    return {
        "name": name,
        "type": "function",
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": {
                key: {"type": "string", "description": meaning}
                for key, meaning in fields.items()
            },
            "required": list(fields),
            "additionalProperties": False,
        },
    }


CONFIG = Path.home() / ".config/mona-desk/voice-access.json"


def settings():
    try:
        if CONFIG.is_symlink() or CONFIG.stat().st_mode & 0o077:
            return {}
        values = json.loads(CONFIG.read_text())
        return values if isinstance(values, dict) else {}
    except (OSError, ValueError):
        return {}


def locked_voice():
    return settings().get("locked_public") is True


async def activity():
    async def snapshot(folder):
        dashboard = analytics.Dashboard()
        await dashboard.load(folder, lambda: None)
        if not dashboard.data or not dashboard.name or dashboard.name.isdecimal():
            return None
        events, people, pageviews = dashboard.data[:3]
        return {
            "project": dashboard.name,
            "events": events,
            "people": people,
            "pageviews": pageviews,
        }

    folders = analytics.projects(analytics.ROOT)
    if not folders:
        raise ValueError("No analytics projects linked")
    async with asyncio.timeout(23):
        rows = await asyncio.gather(*(snapshot(f) for f in folders))
    return {
        "last_hours": 24,
        "projects": [r for r in rows if r],
        "partial": None in rows,
    }


TOOLS = [
    spec(
        "calendar_events",
        "Read the user's Google Calendar across visible calendars, including personal plans, bookings, availability and conflicts. "
        f"Use an inclusive Europe/London date range of up to {agenda.MAX_DAYS} days. Determine dates from the user's intent and the supplied local clock.",
        start="First local date, YYYY-MM-DD",
        end="Last local date, YYYY-MM-DD (same as start for one day)",
    ),
    spec(
        "inbox_unread",
        "Get unread message counts by inbox for the user's approved Gmail accounts. Counts only. No message or sender access.",
    ),
]

LABELS = {
    "calendar_events": "Checking calendar…",
    "busy_times": "Checking availability…",
    "unread_total": "Checking mail…",
    "mail_search": "Searching mail…",
    "mail_read": "Reading mail…",
    "inbox_unread": "Checking inboxes…",
    "posthog_activity": "Checking PostHog…",
    **{
        name: "Checking "
        + {
            "google_drive": "Drive",
            "github": "GitHub",
            "google_contacts": "Contacts",
            "chatgpt_space": "Pages",
            "vercel": "Vercel",
            "automations": "schedules",
            "sites": "Sites",
        }[method.split(".")[0]]
        + "…"
        for name, (method, *_) in connected_reads.READS.items()
    },
}


def specs(*, locked=False):
    config = settings()
    if locked:
        if not (
            config.get("locked_public") is True and config.get("locked_summary") is True
        ):
            return []
        cal = (
            TOOLS[0]
            if config.get("locked_calendar_titles") is True
            else spec(
                "busy_times",
                "Check calendar availability without titles. Dates are inclusive Europe/London dates.",
                start="First local date YYYY-MM-DD",
                end="Last local date YYYY-MM-DD",
            )
        )
        return [
            cal,
            spec(
                "unread_total",
                "Get a single combined unread message count, no account names or messages.",
            ),
        ]
    tools = list(TOOLS)
    if config.get("mail_content") is True:
        tools.extend(
            [
                spec(
                    "mail_search",
                    "Find messages in linked Gmail inboxes. Returns up to five previews per account. Use inbox_unread for counts.",
                    query="Gmail search query",
                ),
                spec(
                    "mail_read",
                    "Read the body of one email identified with mail_search. No attachments.",
                    account="Account alias as returned by mail_search",
                    message_id="ID as returned by mail_search",
                ),
            ]
        )
    if config.get("posthog") is True:
        tools.append(
            spec(
                "posthog_activity",
                "Look up actual project traffic and usage totals in PostHog for the last 24 hours. Events, people and pageviews per linked project.",
            )
        )
    if config.get("connected_reads") is True:
        for name, (_, description, field, _) in connected_reads.READS.items():
            fields = {field: description} if field else {}
            tools.append(spec(name, description, **fields))
    return tools


async def lookup(name, args, make_client, *, locked=False):
    """Validate model arguments independently of the schema."""
    if not isinstance(args, dict) or name not in {
        t["name"] for t in specs(locked=locked)
    }:
        raise ValueError("Unknown voice tool")
    if name in ("calendar_events", "busy_times") and set(args) != {"start", "end"}:
        raise ValueError("Use start and end only")
    if name in ("inbox_unread", "unread_total", "posthog_activity") and args:
        raise ValueError("No parameters expected")
    if name == "posthog_activity":
        return await activity()
    client = make_client()
    try:
        if name in connected_reads.READS:
            return await connected_reads.read(client, name, args)
        if name in ("calendar_events", "busy_times"):
            result = await agenda.lookup(client, **args)
            if name == "calendar_events":
                return result
            return {
                "busy": [
                    [event["start"], event["end_exclusive"]]
                    for event in result["events"]
                    if event["busy"]
                ],
                "partial": result["partial"],
            }
        if name in ("inbox_unread", "unread_total"):
            result = await inboxes.unread(client)
            if name == "inbox_unread":
                return result
            if result["partial"]:
                raise RuntimeError("Incomplete count")
            return {"unread_total": sum(result["unread"].values())}
        if name in ("mail_search", "mail_read"):
            return await inboxes.messages(client, name, args)
        raise ValueError("Unknown voice tool")
    finally:
        await client.close()


def result(data, success=True):
    return {
        "success": success,
        "contentItems": [
            {"type": "inputText", "text": json.dumps(data, ensure_ascii=False)}
        ],
    }
