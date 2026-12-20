"""No live microphone, network, account, project or audio output required."""

import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import handsfree
import inboxes
import prefs
from desk import BACK, DOWN, ENTER, KEYS, LEFT, RIGHT, UP, Desk


async def check_counts(path):
    path.write_text('{"Personal": "link_first", "Work": "link_second"}')
    path.chmod(0o600)
    client = AsyncMock(thread="test")
    client.result.side_effect = [
        {
            "structuredContent": {
                "labels": [{"id": "INBOX", "messagesUnread": 4, "threadsUnread": 1}]
            }
        },
        {"isError": True},
    ]
    text = await inboxes.unread(client, path)
    assert text == {"unread": {"Personal": 4, "Work": None}, "partial": True}
    assert client.send.await_count == 2
    for call in client.send.await_args_list:
        assert call.args[0] == "mcpServer/tool/call"
        assert call.kwargs["tool"] == "gmail.list_labels"
        assert call.kwargs["arguments"]["label_names"] == ["INBOX"]
    assert "link_" not in str(text)
    path.chmod(0o644)
    assert not inboxes.accounts(path)


async def check(path):
    await check_counts(path.with_name("inboxes.json"))
    for phrase in [
        "Hello Mona",
        "play Hey Mona now",
        "Hey Google",
        "Hey mother",
        "Hey monaco",
    ]:
        assert handsfree.question(phrase) is None
    assert handsfree.question("Hey, Mona!  What time is it?") == "What time is it?"
    assert handsfree.question("Hey Mona.") == ""
    with patch.object(
        handsfree.engine, "sandbox", return_value=["bwrap", "--"]
    ) as sandbox:
        args = handsfree.codex_args()
        sandbox.assert_called_once_with(None, 2, edit=False)
        assert args[args.index("--sandbox") + 1] == "read-only"
        assert "--ephemeral" in args and "--yolo" not in args
        assert 'web_search="live"' in args and "features.shell_tool=false" in args
        private = handsfree.codex_args(projects=True)
        sandbox.assert_called_with(handsfree.engine.ROOT, 2, edit=False)
        assert (
            'web_search="disabled"' in private and "features.shell_tool=true" in private
        )
        assert private[private.index("--sandbox") + 1] == "read-only"
        assert all("apps._default.enabled=false" in cmd for cmd in (args, private))

    for request in (
        "Games installed on Mona",
        "What games do you have?",
        "Are there any games?",
        "Which games can I play?",
    ):
        answer = handsfree.game_answer(request)
        assert all(name in answer for name, _ in handsfree.games.MENU)
    for request in (
        "What games are on tonight?",
        "Which games are on Steam?",
        "What games are on TV?",
        "Which projects have games?",
    ):
        assert handsfree.game_answer(request) is None

    weather = "What's the weather today?"
    assert not handsfree.useful_search({"results": []})
    assert not handsfree.useful_search({"status": "failed"})
    assert handsfree.useful_search({"results": [{"title": "Forecast"}]})
    assert "couldn’t verify" in handsfree.speech_answer("Warm.", False, False)
    assert (
        handsfree.speech_answer("Warm. [Forecast](https://example.org)", True, False)
        == "Warm. Forecast"
    )
    assert handsfree.speech_answer("LOCAL_PROJECTS", True, False) != "LOCAL_PROJECTS"
    client = handsfree.WarmCodex()
    client.proc = Mock(returncode=None)
    client.thread = "t"
    client.voice_turn = AsyncMock(side_effect=["LOCAL_PROJECTS", "Twelve.", "LIVE_WEB"])
    client.on_search = Mock()
    with patch.object(
        handsfree, "ask", AsyncMock(side_effect=["Peach.", "Warm."])
    ) as local:
        request = "Read the file in my project."
        assert await client.reply(request) == "Peach."
        local.assert_awaited_once_with(request, projects=True)
        assert await client.reply("Seven plus five?") == "Twelve."
        assert await client.reply(weather) == "Warm."
        client.on_search.assert_called_once()
        local.assert_awaited_with(weather)

    s = Desk(server=Mock(), settings=prefs.Settings(path))
    s.voice = Mock(pending=False)
    s.connected = True
    s.assistant = a = handsfree.Assistant(s)
    s.music.web_enabled = True
    a.model = object()
    s.t.insert("keep my draft")

    def tap(*keys):
        for k in keys:
            code = next(c for c in KEYS if KEYS[c] == k)
            for value in (1, 2, 0):
                s.key(code, value)

    assert not a.eligible()
    tap(UP, ENTER, DOWN, DOWN, RIGHT, BACK)
    assert s.mode == "apps" and prefs.Settings(path).wake and a.eligible()
    for mode in (
        "test",
        "terminal",
        "settings",
        "spotify",
        "home",
        "morse",
        "pairs",
        "posthog",
    ):
        s.mode = mode
        assert a.eligible()
    s.mode = "locked"
    assert not a.eligible()
    s.mode = "apps"
    s.music.process = object()
    assert a.eligible()
    s.voice.pending = True
    assert not a.eligible()
    s.voice.pending = False
    s.music.process = None
    s.connected = False
    assert not a.eligible()
    s.connected = True

    a.listen = AsyncMock()
    spoken = asyncio.Event()

    async def say(answer):
        assert a.stage == "Speaking" and answer == "Twelve."
        assert s.frame().size == (480, 320)
        spoken.set()
        await asyncio.Event().wait()

    a.speaker.say = AsyncMock(side_effect=say)
    a.speaker.voice = object()
    with (
        patch.object(handsfree.WarmCodex, "start"),
        patch.object(handsfree, "ask", AsyncMock(return_value="Twelve.")) as ask,
    ):
        for empty in (None, "", "Cancel.", "never mind", "STOP"):
            a.listen.return_value = empty
            await a.run()
            assert not a.active
        ask.assert_not_awaited()
        a.listen.return_value = "What is seven plus five?"
        s.mode = "terminal"
        a.sync()
        await asyncio.wait_for(spoken.wait(), 2)
        tap(ENTER)
        tap(BACK)
        await a.pause()
        assert not a.active and not a.words and not a.answer
        ask.assert_not_awaited()
        assert s.mode == "terminal"
        s.mode = "apps"
        assert "".join(s.t.draft) == "keep my draft" and not s.replay.pcm
        assert not s.server.mock_calls
        a.listen.return_value = "What games are installed on Mona?"
        a.speaker.say = AsyncMock()
        with patch.object(handsfree.WarmCodex, "reply", AsyncMock()) as reply:
            await a.run()
            reply.assert_not_awaited()
            a.speaker.say.assert_awaited_once()
            assert "Daisy Dash and Pairs" in a.speaker.say.await_args.args[0]
        a.listen.return_value = "play golden hour by JVKE"
        with (
            patch.object(handsfree.WarmCodex, "reply", AsyncMock()) as reply,
            patch.object(handsfree.spotify.web_player, "browser_pid", return_value=17),
        ):
            await a.run()
            reply.assert_not_awaited()
            web = s.music.process
            assert s.song is None and s.mode == "spotify" and web.browsing
            assert web.query == web.autoplay == "golden hour by JVKE"
            tap(BACK)
            assert not web.autoplay
            s.music.process = None
            tap(BACK)
        a.listen.return_value = "I'd really love to hear Golden Hour"
        with patch.object(
            handsfree.WarmCodex,
            "reply",
            AsyncMock(return_value="SONG_DRAFT Golden Hour"),
        ):
            await a.run()
            assert s.song == "Golden Hour"
            tap(BACK)
            assert "".join(s.t.draft) == "keep my draft" and not s.music.process

    tap(UP, ENTER, DOWN, DOWN, LEFT, BACK)
    assert not prefs.Settings(path).wake and not a.eligible()
    print(
        "PASS  Wake switch, local games, live search, read-only projects, cancellation, draft and lock"
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        asyncio.run(check(Path(d) / "display.json"))
