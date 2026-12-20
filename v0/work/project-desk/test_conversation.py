"""Offline tests for music interruption, replies, local privacy and autoplay."""

import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import handsfree as h
import prefs
import spotify
from desk import Desk


async def audio_checks():
    quiet = bytes(h.BLOCK)
    loud = b"\x00\x08" * (h.BLOCK // 2)

    async def reply(data, key="fixture"):
        mic = asyncio.StreamReader()
        mic.feed_data(data)
        mic.feed_eof()
        return await h.followup_capture(mic, None, Mock(), key, 50)

    with patch.object(h.eleven, "transcribe", AsyncMock(return_value="London")) as stt:
        assert not await reply(quiet * 30 + loud + quiet * 39)
        stt.assert_not_awaited()
        spoken = quiet * 55 + loud * 2 + quiet * 8
        assert await reply(spoken) == "London"
        stt.assert_awaited_once()
        with patch.object(h, "decode_local", return_value="London") as fallback:
            assert await reply(spoken, None) == "London"
            assert fallback.call_args.args[-1] is True
            stt.side_effect = OSError()
            assert await reply(spoken) == "London"


async def conversation(path):
    s = Desk(server=Mock(), settings=prefs.Settings(path))
    s.connected = s.settings.wake = s.music.web_enabled = True
    s.voice = Mock(pending=False)
    s.paint = Mock()
    s.assistant = a = h.Assistant(s)
    a.model = a.speaker.voice = object()
    actions = []
    speaking = []
    playing = True
    title = "Original"
    paused = asyncio.Event()
    waiting = asyncio.Event()

    def media(pid, action, airplay, web):
        nonlocal playing
        assert web and not airplay and pid == 43
        if action:
            actions.append(action)
            playing = action == "Play"
        return spotify.Track(title=title, playing=playing, connected=True)

    async def capture(*args):
        # Pause must complete before the question is finished, even if the
        # assistant starts from a different app with no cached music state.
        await asyncio.wait_for(asyncio.shield(a.interruption), 2)
        assert not playing
        paused.set()
        return words

    async def say(answer):
        assert not playing
        speaking.append(answer)

    async def follow(*args):
        assert a.active and "Listening" in a.stage and not playing
        waiting.set()
        if isinstance(response, asyncio.Event):
            await response.wait()
        return response

    a.speaker.say = say
    with (
        patch.object(spotify.web_player, "browser_pid", return_value=43),
        patch.object(spotify, "player", side_effect=media),
        patch.object(h.WarmCodex, "start"),
        patch.object(h.replay, "pico_node", AsyncMock(return_value="mic")),
        patch.object(
            h.asyncio,
            "create_subprocess_exec",
            AsyncMock(return_value=Mock(returncode=0)),
        ),
        patch.object(h, "detect", AsyncMock(return_value=([], 45))),
        patch.object(h.eleven, "credential", return_value="fixture"),
        patch.object(h, "cloud_capture", side_effect=capture),
        patch.object(h, "followup_capture", side_effect=follow) as followup,
        patch.object(
            h.WarmCodex,
            "reply",
            AsyncMock(side_effect=["Which city?", "London is lovely."]),
        ) as agent,
    ):
        words, response = "Tell me about a city", "London."
        await a.run()
        assert actions == ["Pause", "Play"] and paused.is_set() and waiting.is_set()
        assert speaking == ["Which city?", "London is lovely."]
        assert agent.await_args.args[0] == "London."
        followup.assert_awaited_once()
        actions.clear()
        words = "what is seven plus five"
        await a.run()
        assert speaking[-1] == "Twelve." and actions == ["Pause", "Play"]
        followup.assert_awaited_once()
        for words in (None, "Cancel", "Never mind"):
            actions.clear()
            await a.run()
            assert actions == ["Pause", "Play"]
        words, response = "play a song", None
        actions.clear()
        await a.run()
        assert actions == ["Pause", "Play"] and not s.music.process
        # Cancelling while the mic is open must finish cleanup, never submit
        # a partial title and rearm normally for the next wake.
        waiting.clear()
        actions.clear()
        response = asyncio.Event()
        a.sync()
        await asyncio.wait_for(waiting.wait(), 2)
        assert not playing
        await a.pause()
        assert not a.active and not s.music.process and actions == ["Pause", "Play"]
        words = "pause the music"
        actions.clear()
        await a.run()
        assert actions == ["Pause"]
        words = "Cancel"
        actions.clear()
        await a.run()
        assert not actions
        playing = True
        receipt = await s.music.interrupt()
        title = "Changed elsewhere"
        await s.music.restore(receipt)
        assert actions == ["Pause"]
        playing = True
        words, response = "Play music.", "Golden Hour by JVKE"
        actions.clear()
        await a.run()
        assert actions == ["Pause"] and s.song is None
        assert s.music.process.autoplay == response
        assert speaking[-1] == "What would you like to hear?"
        assert agent.await_count == 2
        assert a.interruption is None and not a.active
        s.music.process.close_view()
        playing = True
        waiting.clear()
        actions.clear()
        response = asyncio.Event()
        a.sync()
        await asyncio.wait_for(waiting.wait(), 2)
        s.lock()
        await a.pause()
        assert not a.active and s.mode == "locked" and actions == ["Pause"]
        assert not s.music.process.autoplay and not a.eligible()

        a.allow_locked = a.locked_spotify = True
        playing = True
        actions.clear()
        words = "What is seven plus five?"
        await a.run()
        assert actions == ["Pause", "Play"] and speaking[-1] == "Twelve."
        words, response = "Play a song", "Example by Artist"
        actions.clear()
        with patch.object(
            s.music.process, "play_locked", AsyncMock(return_value=True)
        ) as play:
            await a.run()
            play.assert_awaited_once_with(s, response)
            assert actions == ["Pause"] and s.settings.locked and s.mode == "locked"
            assert not s.music.process.browsing and s.song is None
        actions.clear()
        playing = True
        words = "Pause the music"
        await a.run()
        assert actions == ["Pause"] and not playing and s.settings.locked
        print("PASS  Locked wake interruption, resume, replacement and explicit pause")


async def check():
    await audio_checks()
    assert h.asks_question("Which city?”") and not h.asks_question("All done.")
    with tempfile.TemporaryDirectory() as d:
        await conversation(Path(d) / "display.json")
    client = h.WarmCodex()
    client.thread = "test"
    client.proc = Mock(returncode=None)
    client.voice_turn = AsyncMock(return_value="LOCAL_PROJECTS")
    with patch.object(
        h, "ask", AsyncMock(side_effect=["Which folder?", "It is clean."])
    ) as local:
        await client.reply("What have I been working on?")
        await client.reply("The first one.")
        client.voice_turn.assert_awaited_once()
        assert (
            local.await_args.kwargs["projects"]
            and "Which folder?" in local.await_args.args[0]
        )
    print(
        "PASS  Pause during speech, context, timeout, cancelled wake, paused and changed tracks, automatic song reply"
    )


if __name__ == "__main__":
    asyncio.run(check())
