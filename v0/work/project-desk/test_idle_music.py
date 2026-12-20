"""Test the clock player with fake media sessions and an untouched terminal."""

import asyncio
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import clocks
import prefs
import spotify
import web_player
from desk import BACK, ENTER, KEYS, LEFT, RIGHT, Desk

CODES = {key: code for code, key in KEYS.items()}
SONG = spotify.Track("golden hour", "JVKE", True, 88, 209, True)


def artwork():
    now = datetime(2026, 7, 7, 9, 41)
    for style in (0, 1):
        plain = clocks.clock(now, style)
        playing = clocks.clock(now, style, SONG)
        assert playing.size == plain.size == (480, 320)
        assert plain.crop((52, 228, 430, 305)) != playing.crop((52, 228, 430, 305))
        for song in (
            replace(SONG, playing=False),
            replace(SONG, position=0),
            replace(SONG, position=9999),
            replace(SONG, title="Long song name " * 10, artist="Long name " * 15),
            replace(SONG, artist="", duration=0, controls=False),
        ):
            assert clocks.clock(now, style, song) != playing
        assert plain == clocks.clock(now, style)


async def check(path):
    current = SONG
    actions = []

    def player(pid, action, airplay, browser):
        nonlocal current
        assert (pid, airplay, browser) == (43, False, True)
        if action:
            actions.append(action)
            if action in ("Pause", "Play"):
                current = replace(current, playing=action == "Play")
        return current

    s = Desk(server=Mock(), settings=prefs.Settings(path))
    s.voice = Mock(pending=False)
    s.connected = True
    s.paint = Mock()
    s.mode = "terminal"
    s.t.insert("keep this draft")
    s.send_live = Mock()
    s.music.web_enabled = True
    s.music.airplay = False

    async def refresh():
        s.music.due = 0
        s.poll_music()
        await asyncio.gather(*s.tasks)

    async def tap(key):
        for value in (1, 2, 0):
            s.key(CODES[key], value)
        await asyncio.gather(*s.tasks)
        assert not s.held and not s.swallowed

    with (
        patch.object(web_player, "browser_pid", return_value=43) as pid,
        patch.object(web_player, "Browser") as launch,
        patch.object(spotify, "player", side_effect=player) as read,
    ):
        await refresh()
        read.assert_not_called()
        s.last_input -= 61
        s.update_idle()
        await refresh()
        assert s.idle and s.idle_track() == current and s.music.process is None
        assert s.frame().size == (480, 320)
        s.dial_update((10, False, 0))
        s.dial_update((11, False, 1))
        assert s.idle and s.idle_track() == current
        for key in (LEFT, RIGHT, ENTER):
            await tap(key)
        assert s.idle and not s.idle_track().playing
        await tap(ENTER)
        assert s.idle_track().playing
        assert actions == ["Previous", "Next", "Pause", "Play"]
        await tap(ENTER)
        s.idle_pause_until = 1
        await refresh()
        assert s.idle and not s.idle_track()
        current = replace(SONG, title="Next track")
        await refresh()
        assert s.idle_track() == current
        await tap(BACK)
        assert not s.idle and s.mode == "terminal"
        assert "".join(s.t.draft) == "keep this draft"
        s.send_live.assert_not_called()
        s.last_input -= 61
        s.update_idle()
        current = replace(SONG, controls=False)
        await refresh()
        assert s.idle_track() == current
        await tap(ENTER)
        assert not s.idle and len(actions) == 5
        s.last_input -= 61
        s.update_idle()
        pid.return_value = None
        await refresh()
        assert s.idle and not s.idle_track()
        launch.assert_not_called()
        pid.return_value = 43
        current = SONG
        await refresh()
        s.lock()
        read.reset_mock()
        await refresh()
        read.assert_not_called()
        assert s.mode == "locked" and not s.idle_track()
        locked = s.frame()
        s.music.track = replace(SONG, title="Never on the lock screen")
        assert locked == s.frame()

    print(
        "PASS  Clock artwork, background playback, previous/pause/next, dial, expiry, terminal, lock and missing browser"
    )


if __name__ == "__main__":
    artwork()
    with TemporaryDirectory() as tmp:
        asyncio.run(check(Path(tmp) / "prefs.json"))
