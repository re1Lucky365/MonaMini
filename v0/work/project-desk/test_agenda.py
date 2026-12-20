"""Synthetic events only. Never loads a live profile."""

import asyncio
from datetime import timedelta
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

import agenda


def cases():
    lo, hi = agenda.bounds("2026-05-02", "2026-05-02")
    assert lo.utcoffset() == timedelta(hours=1)
    for dates in (
        ("yesterday", "tomorrow"),
        ("2026-12-01", "2026-11-30"),
        ("2026-01-01", "2026-05-01"),
        ("2026-02-30", "2026-03-01"),
    ):
        try:
            agenda.bounds(*dates)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid date range")
    lo, hi = agenda.bounds("2026-03-29", "2026-03-29")
    assert hi.timestamp() - lo.timestamp() == 23 * 3600
    lo, hi = agenda.bounds("2026-05-02", "2026-05-02")
    first = {
        "id": "a",
        "summary": "Sample",
        "start": "2026-05-02T12:00:00Z",
        "end": "2026-05-02T13:00:00Z",
    }
    other = dict(first, id="b", summary="Hidden", visibility="private")
    all_day = {"summary": "Holiday", "start": "2026-05-02", "end": "2026-05-03"}
    examples = [
        first,
        first,
        other,
        all_day,
        dict(first, id="c", summary="Ignore", my_response_status="declined"),
        dict(first, id="d", summary="Ignore", status="cancelled"),
    ]
    result = agenda.summary(examples, lo, hi, False)
    assert len(result["events"]) == 3 and not result["partial"]
    titles = [r["title"] for r in result["events"]]
    assert titles == ["Holiday", "Sample", "Private event"]
    assert result["events"][1]["start"] == "2026-05-02T13:00+01:00"
    assert agenda.summary([], lo, hi, True)["partial"] is True
    assert agenda.summary([all_day, {}], lo, hi, False)["partial"] is True
    return lo, first


async def pages():
    now, event = cases()
    client = AsyncMock(thread="synthetic")
    rounds = iter((False, True))

    async def response():
        if not next(rounds):
            yield {"id": 101}
            yield {"id": 11, "result": {"isError": True}}
            yield {
                "id": 10,
                "result": {
                    "structuredContent": {"events": [event], "next_page_token": "more"}
                },
            }
        else:
            yield {"id": 12, "result": {"structuredContent": {"events": [event]}}}

    client.receive = response
    results, partial = await agenda.day_events(
        client, count(10), [{"id": "one"}, {"id": "two"}], now, now + timedelta(days=1)
    )
    assert partial and results == [event, event]
    assert client.send.await_count == 3
    assert client.send.await_args.kwargs["arguments"]["next_page_token"] == "more"
    assert client.send.await_args.kwargs["arguments"]["calendar_id"] == "one"
    assert all(
        c.kwargs["tool"] == "google_calendar.search_events"
        for c in client.send.await_args_list
    )


async def lookup():
    client = AsyncMock(thread="synthetic")
    client.result.return_value = {
        "structuredContent": {
            "calendars": [
                {"id": "main", "primary": True},
                {"id": "off", "selected": False},
                {"id": "hidden", "selected": True, "hidden": True},
            ]
        }
    }
    event = {
        "id": "internal_id",
        "summary": "Reservation",
        "visibility": "private",
        "start": "2026-12-24T16:00:00Z",
        "end": "2026-12-24T17:00:00Z",
        "description": "secret",
        "attendees": ["person@example.org"],
    }
    other = dict(event, summary="Outside", start="2026-12-27", end="2026-12-28")

    async def response():
        yield {"id": 11, "result": {"structuredContent": {"events": [event, other]}}}

    client.receive = response
    with (
        TemporaryDirectory() as tmp,
        patch.object(agenda, "CONFIG", Path(tmp) / "calendar.json"),
    ):
        assert not agenda.allow_private_titles()
        for bad in ("{}", "broken", "[]", '{"speak_private_titles":"false"}'):
            agenda.CONFIG.write_text(bad)
            assert not agenda.allow_private_titles()
        agenda.CONFIG.write_text('{"speak_private_titles":true}')
        result = await agenda.lookup(client, "2026-12-24", "2026-12-26")
        assert [call.kwargs["tool"] for call in client.send.await_args_list] == [
            "google_calendar.list_calendars",
            "google_calendar.search_events",
        ]
        args = client.send.await_args.kwargs["arguments"]
        assert args["calendar_id"] == "main" and args["timezone_str"] == "Europe/London"
        assert args["time_min"] == "2026-12-24T00:00:00+00:00"
        assert args["time_max"] == "2026-12-27T00:00:00+00:00"
        assert "query" not in args
        assert [e["title"] for e in result["events"]] == ["Reservation"]
        assert not any(
            k in str(result) for k in ("secret", "internal_id", "example.org")
        )
        agenda.CONFIG.write_text('{"speak_private_titles":false}')
        result = await agenda.lookup(client, "2026-12-24", "2026-12-26")
        assert [e["title"] for e in result["events"]] == ["Private event"]
        assert "@" not in agenda.title(
            dict(event, summary="Lunch mail@example.com https://example.com"), True
        )


if __name__ == "__main__":
    asyncio.run(pages())
    asyncio.run(lookup())
    print(
        "PASS  Model-supplied dates, London time, privacy, pagination and incomplete results"
    )
