"""Exercise the real stdio voice path with synthetic events and no live accounts."""

import asyncio
import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, Mock, call, patch

import handsfree as h
import prefs
import voice_tools as tools
from desk import Desk


def client(locked=False):
    c = h.WarmCodex(locked=locked)
    c.thread = "test"
    c.proc = Mock(returncode=None, stdout=asyncio.StreamReader())
    c.proc.stdin.drain = AsyncMock()
    c.allowed_tools = {t["name"] for t in tools.specs(locked=locked)}
    return c


def feed(c, method, id=None, **params):
    e = {"method": method, "params": {"threadId": "test", **params}}
    if id is not None:
        e["id"] = id
    c.proc.stdout.feed_data(json.dumps(e).encode() + b"\n")


def done(c, text):
    feed(c, "item/completed", item={"type": "agentMessage", "text": text})
    feed(c, "turn/completed", turn={"status": "completed"})


async def check_connected():
    attrs = {"readOnlyHint": True, "openWorldHint": False, "destructiveHint": False}
    inventory = {
        "data": [
            {
                "name": "codex_apps",
                "tools": {"google_drive.search": {"annotations": attrs}},
            }
        ]
    }
    google = AsyncMock(thread="fixture")
    google.result.side_effect = [
        inventory,
        {"structuredContent": {"name": "Sample", "api_key": "private"}},
    ]
    with patch.object(tools, "settings", return_value={"connected_reads": True}):
        result = await tools.lookup(
            "drive_search", {"query": "project"}, lambda: google
        )
        assert "Sample" in result["data"] and "private" not in str(result)
        assert google.send.await_args.kwargs["tool"] == "google_drive.search"
        google.close.assert_awaited_once()
        for bad in (
            ("drive_read", {"url": "https://somewhere.example.org"}),
            ("drive_search", {"query": "a", "tool": "gmail.send"}),
            ("gmail.send", {}),
        ):
            try:
                await tools.lookup(*bad, lambda: google)
            except ValueError:
                pass
            else:
                raise AssertionError("Forbidden tool or args")
        attrs["readOnlyHint"] = False
        google.send.reset_mock()
        google.result.side_effect = [inventory]
        try:
            await tools.lookup("drive_search", {"query": "X"}, lambda: google)
        except ValueError:
            pass
        else:
            raise AssertionError("Accepted changed tool permissions")
        assert (
            google.send.await_count == 1
            and google.send.await_args.args[0] == "mcpServerStatus/list"
        )
    assert "drive_search" not in {t["name"] for t in tools.specs()}


async def check_scopes():
    policy = {
        "locked_public": True,
        "locked_summary": True,
        "locked_calendar_titles": True,
        "posthog": True,
        "mail_content": True,
        "connected_reads": True,
    }
    with patch.object(tools, "settings", return_value=policy):
        assert client(True).allowed_tools == {"calendar_events", "unread_total"}
        assert {
            "mail_search",
            "mail_read",
            "calendar_events",
            "drive_read",
            "posthog_activity",
        } <= client().allowed_tools
        for name in (
            "inbox_unread",
            "mail_read",
            "mail_search",
            "drive_read",
            "posthog_activity",
            "gmail.send",
        ):
            make = Mock()
            try:
                await tools.lookup(name, {}, make, locked=True)
            except ValueError:
                pass
            else:
                raise AssertionError(name)
            make.assert_not_called()
        with patch.object(
            tools.inboxes,
            "unread",
            AsyncMock(return_value={"unread": {"John": 7, "Sue": 2}, "partial": False}),
        ):
            assert await tools.lookup("unread_total", {}, AsyncMock, locked=True) == {
                "unread_total": 9
            }
        policy["locked_calendar_titles"] = False
        arg = {"start": "2027-01-16", "end": "2027-01-16"}
        with patch.object(
            tools.agenda,
            "lookup",
            AsyncMock(
                return_value={
                    "events": [
                        {
                            "title": "test",
                            "start": "a",
                            "end_exclusive": "b",
                            "busy": True,
                        }
                    ],
                    "partial": False,
                }
            ),
        ):
            assert await tools.lookup("busy_times", arg, AsyncMock, locked=True) == {
                "busy": [["a", "b"]],
                "partial": False,
            }
        policy["locked_summary"] = False
        assert not client(True).allowed_tools
        fake = AsyncMock(thread="thread")
        fake.result.side_effect = [
            {"structuredContent": {"emails": [{"id": "abc", "subject": "example"}]}},
            {
                "structuredContent": {
                    "payload": {
                        "parts": [
                            {"mime_type": "text/plain", "body": {"content": "hello"}},
                            {
                                "filename": "secret",
                                "mime_type": "text/plain",
                                "body": {"content": "secret"},
                            },
                        ]
                    }
                }
            },
        ]

        def make():
            return fake

        with patch.object(
            tools.inboxes, "accounts", return_value={"Example": "link_sample"}
        ):
            rows = await tools.lookup("mail_search", {"query": "example"}, make)
            assert "link_sample" not in str(rows)
            assert rows["messages"][0]["account"] == "Example"
            result = await tools.lookup(
                "mail_read", {"account": "Example", "message_id": "abc"}, make
            )
            assert result == {"text": "hello", "partial": False}
            assert [c.kwargs["tool"] for c in fake.send.await_args_list] == [
                "gmail.search_emails",
                "gmail.read_email",
            ]
    print(
        "PASS  Only selected locked summaries, aggregated counts, account isolation and email text"
    )


async def check(path):
    settings = path / "voice-access.json"
    settings.write_text('{"locked_public":true,"posthog":true}')
    settings.chmod(0o600)
    tools.CONFIG = settings
    await check_connected()
    await check_scopes()
    args = {"start": "2027-03-12", "end": "2027-03-16"}
    # Arbitrary spoken text must reach Codex. Only the tool it selects gets called.
    c = client()
    c.on_tool = Mock()
    feed(c, "item/tool/call", 0, tool="calendar_events", arguments=args)
    done(c, "A short walk.")
    with (
        patch.object(tools, "lookup", AsyncMock(return_value={"events": []})) as lookup,
        patch.object(h, "ask", AsyncMock()) as fallback,
    ):
        assert await c.reply("Could I squeeze a walk in?") == "A short walk."
        lookup.assert_awaited_once_with(
            "calendar_events", args, h.WarmCodex, locked=False
        )
        c.on_tool.assert_called_once()
        payload = json.loads(c.proc.stdin.write.call_args.args[0])
        assert payload["id"] == 0 and payload["result"]["success"]
        for command in ("LIVE_WEB", "LOCAL_PROJECTS", "SONG_DRAFT hidden"):
            done(c, command)
            assert await c.reply("Go on") != command
        fallback.assert_not_awaited()

    for name, arguments in (
        ("calendar_events", {"start": "missing", "end": "bad"}),
        ("inbox_unread", {"query": "mail"}),
        ("posthog_activity", {"query": "anything"}),
        ("gmail.send", {}),
    ):
        fake = AsyncMock()
        try:
            await tools.lookup(name, arguments, lambda fake=fake: fake)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid arguments accepted")
        fake.send.assert_not_awaited()

    for locked, method, thread, name in (
        (True, "item/tool/call", "test", "calendar_events"),
        (False, "item/tool/call", "foreign", "inbox_unread"),
        (False, "item/tool/call", "test", "gmail.send"),
        (False, "item/commandExecution/requestApproval", "test", "inbox_unread"),
    ):
        c = client(locked)
        feed(c, method, 1, threadId=thread, tool=name, arguments={})
        with patch.object(tools, "lookup", AsyncMock()) as lookup:
            try:
                await c.reply("Test")
            except RuntimeError:
                pass
            else:
                raise AssertionError("Unexpected call accepted")
            lookup.assert_not_awaited()

    c = client(True)
    with patch.object(h, "ask", AsyncMock(return_value="A shower.")) as web:
        done(c, "LOCAL_PROJECTS")
        assert "unlock" in await c.reply("Show files")
        web.assert_not_awaited()
        done(c, "LIVE_WEB")
        assert await c.reply("Will it rain?") == "A shower."
        web.assert_awaited_once_with("Will it rain?")

    screen = Desk(server=Mock(), settings=prefs.Settings(path / "prefs.json"))
    screen.settings.wake = screen.connected = True
    screen.voice = Mock(pending=False)
    screen.paint = Mock()
    screen.music.web_enabled = True
    a = screen.assistant = h.Assistant(screen)
    a.model = a.speaker.voice = object()
    a.speaker.say = AsyncMock()
    a.listen = AsyncMock(return_value="An unusual question")
    started = asyncio.Event()

    async def delayed(*args):
        started.set()
        await asyncio.Event().wait()

    with (
        patch.object(h.WarmCodex, "start"),
        patch.object(h.WarmCodex, "reply", side_effect=delayed),
    ):
        a.sync()
        await asyncio.wait_for(started.wait(), 2)
        screen.lock()
        await a.pause()
        assert not a.active and not a.answer
        a.speaker.say.assert_not_awaited()
        assert screen.mode == "locked" and not a.eligible()
        a.restricted = None
        assert a.eligible()
    with (
        patch.object(h.WarmCodex, "start"),
        patch.object(
            h.WarmCodex, "reply", AsyncMock(return_value="Please unlock first.")
        ),
        patch.object(h.spotify, "song_request") as play,
    ):
        a.listen.return_value = "Play music"
        await a.run()
        assert a.restricted
        a.speaker.say.assert_awaited_once_with("Please unlock first.")
        play.assert_not_called()
    # Opted-in locked playback must use only the hidden Spotify player.
    a.locked_spotify = True
    screen.music.airplay = False
    screen.t.insert("untouched")
    a.speaker.say.reset_mock()
    with (
        patch.object(h.WarmCodex, "start"),
        patch.object(h.WarmCodex, "reply", AsyncMock()) as model,
        patch.object(h.spotify.web_player, "browser_pid", return_value=42),
        patch.object(screen, "draft_song") as draft,
        patch.object(screen, "search_song") as navigate,
        patch.object(screen.music, "restore", AsyncMock()) as restore,
    ):
        screen.music.start()
        player = screen.music.process

        async def request(*phrases):
            a.listen = AsyncMock(side_effect=phrases)
            a.interruption = asyncio.create_task(asyncio.sleep(0, result="receipt"))
            await a.run()
            assert screen.settings.locked and screen.mode == "locked"
            assert not player.browsing and player.frame is None
            assert screen.song is None and "".join(screen.t.draft) == "untouched"

        with (
            patch.object(player, "keyboard", return_value=True) as send,
            patch.object(player, "playback_marker") as probe,
            patch.object(player, "picture") as picture,
            patch.object(screen.music, "confirm_request", AsyncMock(return_value=True)) as confirm,
        ):
            for speech in (
                ("Please play Example by Singer",),
                ("Play a song", "Example by Singer"),
            ):
                probe.side_effect = [(1, True), (1, True), (2, False), (2, True)]
                await request(*speech)
                assert send.call_args_list == [
                    call("F2", "Example by Singer"),
                    call("F4", "Example by Singer"),
                ]
                send.reset_mock()
                restore.assert_not_awaited()
            probe.side_effect = [(2, False), (3, "artist"), (3, "off"), (3, "start"), (3, "shuffled")]
            await request("Play Amber Vale")
            assert send.call_args_list == [
                call("F2", "Amber Vale"), call("F9", "Amber Vale"), call("F8", ""), call("F8", "")
            ]
            assert confirm.await_args.kwargs["artist_only"] is True
            restore.assert_not_awaited()
            send.reset_mock()
            a.speaker.say.assert_awaited_once_with("What would you like to hear?")
            await request("Pause the music")
            restore.assert_not_awaited()
            await request("Play a song", "Never mind")
            restore.assert_awaited_once_with("receipt")
            restore.reset_mock()
            probe.side_effect = [(2, True), OSError("connection lost")]
            await request("Play Example")
            send.assert_called_once_with("F2", "Example")
            restore.assert_not_awaited()
            confirm.return_value = False
            probe.side_effect = [(3, False), (4, True)]
            await request("Play Amber Vale")
            assert confirm.await_args.args[:2] == (player, "Amber Vale")
            restore.assert_not_awaited()
            send.reset_mock()

            def unlocked():
                screen.settings.locked = False
                screen.mode = "apps"
                return 5, True

            probe.side_effect = unlocked
            assert not await player.play_locked(screen, "Example")
            send.assert_not_called()
            screen.settings.locked = True
            screen.mode = "locked"

            def cancel_search():
                player.close_view()
                return 7, True

            probe.side_effect = cancel_search
            assert not await player.play_locked(screen, "Example")
            send.assert_not_called()
            picture.assert_not_called()
            model.assert_not_awaited()
            draft.assert_not_called()
            navigate.assert_not_called()
    print(
        "PASS  Locked Spotify, spoken follow-up, fresh match, cancellation, failure and restoration"
    )
    a.words = "private"
    a.stage = "Thinking…"
    a.active = True
    before = screen.frame().tobytes()
    a.words = a.answer = "new text"
    assert screen.frame().tobytes() == before
    screen.mode = "apps"
    screen.settings.locked = False
    assert not a.eligible()
    assert tools.locked_voice()
    settings.chmod(0o644)
    assert not tools.locked_voice()
    print(
        "PASS  Codex tool selection, isolation, lock transitions, private display and playback guards"
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        asyncio.run(check(Path(d)))
