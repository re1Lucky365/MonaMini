"""Exercise app controls without playing audio or contacting a PostHog account."""

import asyncio
import io
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import analytics
import prefs
import spotify
from desk import BACK, DOWN, ENTER, KEYS, LEFT, RIGHT, TALK, UNDO, UP, Desk, tick

CODES = {k: c for c, k in KEYS.items()}


def check_progress():
    seconds = spotify.airplay_seconds
    # AirPlay's playback clock moves while the metadata timestamp stays put.
    progress = "1137958098/1137964507/1149149928"
    assert seconds(progress, "1140433635/7726362157174", 44100) == 56
    assert seconds(progress, "1140478691/7727383813586", 44100) == 57
    assert seconds("100/20100/40100", "", 1000) == 20
    assert seconds("100/2600/4100", "50/999", 1000) == 2  # seek
    assert seconds("4294966296/0/5000", "2000/999", 1000) == 3
    print("PASS  AirPlay playback clock, missing frame, seek and clock wrap")


async def check(path):
    s = Desk(server=Mock(), settings=prefs.Settings(path / "prefs.json"))
    s.connected = True
    s.voice = Mock(pending=False)
    s.t.insert("unsent")
    s.dashboard = analytics.Dashboard(path / "analytics")

    def hit(*keys):
        for k in keys:
            for v in (1, 1, 2, 0, 0):
                s.key(CODES[k], v)
            assert not s.held
            assert s.frame().size == (480, 320)

    assert s.mode == "apps" and s.app == 0
    hit(TALK, UNDO, ENTER)
    assert s.mode == "home"
    hit(BACK, BACK)
    assert s.mode == "test"
    hit(BACK, UP, ENTER)
    assert s.mode == "settings"
    hit(BACK, UP, RIGHT)
    assert s.mode == "apps" and s.app == 1

    pinfile = path / "airplay.conf"
    pin = spotify.airplay_config(pinfile)
    assert pin == spotify.airplay_config(pinfile) and len(pin) == 4
    assert pinfile.stat().st_mode & 0o077 == 0
    proc = Mock(pid=123, stdout=io.BytesIO())
    s.music.airplay = False
    s.music.web_enabled = False
    proc.poll.return_value = None
    track = spotify.Track("A track", "An artist", True, 30, 100)
    with (
        patch("spotify.CONFIG", pinfile),
        patch("spotify.subprocess.Popen", return_value=proc) as launch,
        patch("spotify.player", return_value=track) as read,
    ):
        hit(ENTER)
        assert s.mode == "spotify"
        poll = asyncio.create_task(tick(s))
        try:
            await asyncio.sleep(0.24)
            assert s.music.track == track
            hit(ENTER, RIGHT, LEFT)
            await asyncio.gather(*s.tasks)
            assert [c.args[1] for c in read.call_args_list] == [
                None,
                "PlayPause",
                "Next",
                "Previous",
            ]
            hit(BACK)
            assert s.mode == "apps" and not proc.terminate.called
            hit(ENTER, UNDO)
            await asyncio.gather(*s.tasks)
            proc.terminate.assert_called_once()
            assert not s.music.process
            proc.stdout = io.BytesIO(b"audio key error 0 1\n")
            hit(ENTER)
            assert not s.music.airplay
            await asyncio.sleep(0.05)
            assert s.music.problem == "Spotify rejected the stream"
            proc.stdout = io.BytesIO()
            hit(DOWN)
            assert s.music.airplay and s.music.pin == pin
            assert str(spotify.AIR_BIN) in launch.call_args.args[0]
            assert pin not in launch.call_args.args[0]
            s.music.track = spotify.Track(title="iPhone audio", playing=True, controls=False)
            before = read.call_count
            hit(ENTER, RIGHT, LEFT)
            assert read.call_count == before
            hit(UNDO)
            await asyncio.gather(*s.tasks)
            assert not s.music.pin and not s.music.process
        finally:
            poll.cancel()
            await asyncio.gather(poll, return_exceptions=True)
    with patch("spotify.subprocess.Popen", side_effect=OSError):
        hit(ENTER)
        assert s.music.error
        hit(BACK)
    print("PASS  Launcher, draft, tester, settings, playback controls and disconnect")

    hit(RIGHT, ENTER, ENTER)
    assert s.mode == "dash"
    dash = s.round
    hit(ENTER, LEFT)
    assert not dash.turns
    for _ in range(7):
        assert dash.tick(dash.due)
    assert dash.score == 1 and dash.body[0] == (14, 6)
    hit(UP, LEFT)
    dash.tick(dash.due)
    dash.tick(dash.due)
    assert dash.body[0] == (13, 5)
    s.pause_game()
    assert not dash.tick(dash.due + 1) and dash.state == "Paused"
    hit(ENTER)
    for _ in range(15):
        dash.tick(dash.due)
    assert dash.state == "Game over"
    hit(ENTER)
    assert dash.state == "Playing" and not dash.score
    hit(BACK, RIGHT, ENTER)
    assert s.mode == "pairs"
    pairs = s.round
    pairs.deck = list(range(6)) * 2
    hit(ENTER, ENTER, RIGHT, ENTER, RIGHT, ENTER)
    assert pairs.moves == 1 and pairs.flipped == [0, 1]
    assert not pairs.tick(pairs.due - 0.01) and pairs.tick(pairs.due)
    for pos in (0, 6, 1, 7, 2, 8, 3, 9, 4, 10, 5, 11):
        while pairs.pos % 4 != pos % 4:
            hit(RIGHT)
        while pairs.pos // 4 != pos // 4:
            hit(DOWN)
        hit(ENTER)
    assert pairs.won and pairs.moves == 7
    hit(ENTER)
    assert not pairs.won and not pairs.moves
    hit(BACK, BACK)
    assert s.mode == "apps"
    print("PASS  Steer, grow, pause, crash, replay, mismatch, solve and reshuffle")

    hit(DOWN, ENTER)
    app = s.dashboard
    assert s.mode == "posthog" and app.adding
    hit(RIGHT, LEFT)
    approved = asyncio.Event()

    async def fake_hog(folder, *args, **options):
        if "--region" in args:
            assert "--read-only" in args
            return {"host": analytics.HOSTS[0], "code": "ABCD-EFGH"}
        if "--wait" in args:
            await approved.wait()
            config = {"host": analytics.HOSTS[0], "projectId": 7}
            (folder / "posthog.json").write_text(json.dumps(config))
            return {}
        if args == ("auth", "status"):
            return {"authenticated": True, "projectName": folder.name}
        assert args == ("query", "run", analytics.QUERY)
        return {"rows": [[30, 4, 12, *range(12)]]}

    with patch("analytics.hog", side_effect=fake_hog):
        hit(ENTER)
        await asyncio.sleep(0)
        assert app.code == "ABCD-EFGH"
        hit(ENTER)
        approved.set()
        await app.job
        assert app.data[:3] == (30, 4, 12) and not app.code
        for number in (7, 8, 9):
            folder = app.root / f"extra-{number}"
            folder.mkdir()
            (folder / "posthog.json").write_text(
                json.dumps({"host": analytics.HOSTS[0], "projectId": number})
            )
        hit(LEFT)
        await app.job
        assert len(app.folders) == 3 and app.name == "extra-9"
        hit(RIGHT, RIGHT)
        await app.job
        assert app.name == "extra-8" and app.data
        hit(UNDO)
        assert app.adding
        hit(BACK, BACK)
        await asyncio.sleep(0)
        assert not app.data and s.mode == "apps"
    assert not s.voice.mock_calls and not s.server.mock_calls
    assert s.t.draft == ["unsent"]
    print("PASS  PostHog read-only link, three projects, wrap, duplicate, cancel, privacy")


if __name__ == "__main__":
    check_progress()
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(check(Path(root)))
