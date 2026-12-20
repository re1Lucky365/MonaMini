"""Test the physical music controls without a browser, login or audio."""

import asyncio
import tempfile
import time
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from PIL import Image

import prefs
import spotify
import web_player
from desk import BACK, ENTER, KEYS, RIGHT, TALK, UNDO, UP, Desk


async def check(path):
    codes = {v: k for k, v in KEYS.items()}
    with (
        patch.object(web_player, "enabled", return_value=True),
        patch.object(web_player, "browser_pid", return_value=42),
        patch.object(
            spotify, "player", return_value=spotify.Track(title="Example")
        ) as player,
    ):
        s = Desk(server=Mock(), settings=prefs.Settings(path))
        s.paint = Mock()
        s.voice = Mock(pending=False)
        s.connected = True

        def tap(key):
            s.key(codes[key], 1)
            s.key(codes[key], 0)

        tap(RIGHT)
        tap(ENTER)
        web = s.music.process
        assert s.mode == "spotify" and s.music.web and web.pid == 42
        await s.music.update(web, None, s.paint)
        assert s.music.track.title == "Example"
        assert s.frame().size == (480, 320)
        for k, action in ((ENTER, "PlayPause"), (RIGHT, "Next")):
            tap(k)
            await asyncio.gather(*s.tasks)
            player.assert_called_with(42, action, False, True)
        tap(UP)
        assert web.browsing
        assert (
            spotify.song_request("Can you play Golden Hour by JVKE on Spotify?")
            == "Golden Hour by JVKE"
        )
        assert spotify.song_request("Play a game") is None
        for phrase in (
            "play golden hour by JVKE",
            "Mona, play Golden Hour by JVKE.",
            "Hey Mona! Play, Golden Hour by J V K E!",
            "Could you please play Golden Hour by JVKE on Spotify?",
            "Golden Hour by JVKE",
            "Play “Golden Hour” by JVKE.",
        ):
            assert spotify.song_request(phrase).casefold() == "golden hour by jvke", (
                phrase
            )
        assert not spotify.song_request("What songs are on Spotify?")
        assert not spotify.song_request("find the song Some Song", play_only=True)
        assert not spotify.song_request("Golden Hour by JVKE", play_only=True)
        assert (
            spotify.song_request("Please put on golden hour", play_only=True)
            == "golden hour"
        )
        for phrase in ("play Amber Vale", "play some Amber Vale",
                       "Hey Mona, play music by Amber Vale.", "Play songs by Amber Vale"):
            assert spotify.song_request(phrase, play_only=True) == "Amber Vale"
        assert spotify.song_request("shuffle Amber Vale", play_only=True) == "Amber Vale"
        assert spotify.song_request("play Amber Vale on shuffle", play_only=True) == "Amber Vale"
        with (
            patch.object(web, "keyboard", return_value=True) as send,
            patch.object(web, "playback_marker") as probe,
            patch.object(asyncio, "sleep", AsyncMock()),
        ):
            probe.side_effect = [(2, x) for x in ("artist", "off", "off", "start", "shuffled")]
            assert await web.finish_artist(lambda: True)
            assert [c.args for c in send.call_args_list] == [("F8", ""), ("F8", "")]
            send.reset_mock()
            probe.side_effect = [(2, x) for x in ("off", "start", "off", "shuffled")]
            assert await web.finish_artist(lambda: True)
            assert send.call_count == 3
            send.reset_mock()
            probe.side_effect = [(2, "start")]
            enabled = iter([True, False])
            assert not await web.finish_artist(lambda: next(enabled))
            send.assert_not_called()
        previous = spotify.Track(title="Unrelated", artist="Another Band", playing=True)
        requested = spotify.Track(title="New song", artist="Singer, Guest", playing=True)
        assert spotify.matches_request("Guest", requested, artist_only=True)
        assert not spotify.matches_request("New song", requested, artist_only=True)
        assert not spotify.matches_request("Singer", previous)
        assert not spotify.matches_request("Singer", spotify.Track(title="Song", artist="Singer"))
        assert spotify.matches_request("Singer", requested)
        assert spotify.matches_request("New Song by Guest", requested)
        assert not spotify.matches_request("New Song by Someone Else", requested)
        with patch.object(spotify, "player", side_effect=[previous, requested]):
            assert await s.music.confirm_request(web, "Singer", lambda: True)
            assert s.music.track == requested
            assert not await s.music.confirm_request(web, "Singer", lambda: False)
        tap(TALK)
        assert s.song_input
        s.speech("Hold TALK to speak", final="Play Song by Artist")
        s.song_input = False
        assert s.song == "Song by Artist" and not s.t.draft
        tap(UNDO)
        assert s.song == "Song by"
        tap(BACK)
        assert s.song is None
        with (
            patch.object(web, "picture", return_value=Image.new("RGB", (480, 320))),
            patch.object(web, "keyboard", return_value=True) as keyboard,
        ):
            s.draft_song("Sample")
            tap(ENTER)
            assert web.query == "Sample" and s.song is None
            await web.refresh(s)
            keyboard.assert_called_once_with("F2", "Sample")
            assert web.large and not web.query and web.wait_results
            web.wait_results = 0
            tap(RIGHT)
            await asyncio.gather(*s.tasks)
            keyboard.assert_called_with("Right", "")
        with (
            patch.object(
                web, "picture", return_value=Image.new("RGB", (480, 320))
            ) as picture,
            patch.object(web, "keyboard", return_value=True) as keys,
            patch.object(s.music, "confirm_request", AsyncMock(return_value=True)) as confirm,
        ):

            async def show(page, playable=True):
                picture.return_value.info.update(page=page, playable=playable)
                web.next_frame = 0
                await web.refresh(s)

            s.search_song("Example", autoplay=True)
            await show(1)
            await show(1)
            await show(2, False)
            keys.assert_called_once_with("F2", "Example")
            await show(2)
            await show(2)
            assert keys.call_count == 2 and not web.browsing
            keys.assert_called_with("F4", "Example")
            with patch.object(web, "finish_artist", AsyncMock(return_value=True)) as shuffle:
                s.search_song("Amber Vale", autoplay=True)
                await show(2)
                await show(3, "artist")
                shuffle.assert_awaited_once()
                assert confirm.await_args.kwargs["artist_only"] is True
                assert confirm.await_args.args[1] == "Amber Vale"
                keys.assert_called_with("F9", "Amber Vale")
                assert not web.browsing
            confirm.return_value = False
            s.search_song("Singer", autoplay=True)
            await show(2)
            await show(3)
            assert not web.browsing and s.song == "Singer" and "Enter" in s.song_status
            tap(BACK)
            for cancel in ("back", "deadline", "lock"):
                keys.reset_mock()
                s.search_song("Example", autoplay=True)
                await show(2)
                if cancel == "back":
                    tap(BACK)
                elif cancel == "deadline":
                    web.wait_results = time.monotonic() - 1
                else:
                    s.lock()
                await show(3)
                assert not web.autoplay
                keys.assert_called_once_with("F2", "Example")
            s.settings.locked = False
            s.mode = "spotify"
            web.browsing = True
        web.large = False
        web.next_frame = 0
        with patch.object(
            web, "picture", return_value=Image.new("RGB", (426, 284))
        ) as grab:
            tap(RIGHT)
            assert web.x > 540
            await web.refresh(s)
            assert s.frame().size == (480, 320)
            tap(ENTER)
            await asyncio.gather(*s.tasks)
            grab.assert_called_with(web.x, web.y, False, True)
            tap(BACK)
            assert not web.browsing and web.frame is None
            tap(UP)
            await web.refresh(s)
            s.lock()
            assert s.mode == "locked" and web.frame is None and not web.browsing
            grab.reset_mock()
            await web.refresh(s, True)
            grab.assert_not_called()
        print("PASS  Web playback, browse, zoom, return and lock")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        asyncio.run(check(Path(d) / "settings.json"))
