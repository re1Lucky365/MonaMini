"""Drive the real Desk keypad handler with synthetic events and isolated preferences."""

import asyncio
from datetime import datetime
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from PIL import Image

import clocks
import desk
import view
import prefs
from desk import ENTER, KEYS, LEFT, RIGHT, UNDO, UP, Desk

codes = {k: c for c, k in KEYS.items()}
chord = (LEFT, UNDO, ENTER)


@patch.object(desk, "UNLOCK_KEYS", frozenset(chord))
@patch.object(desk, "UNLOCK_LEVEL", 12)
def run(path):
    def screen():
        s = Desk(server=Mock(), settings=prefs.Settings(path))
        s.voice = Mock(spec=["pending"], pending=False)
        s.connected = True
        s.paint = Mock()
        s.send_live = Mock()
        s.write = Mock()
        s.t.insert("untouched")
        s.dial_update((12, False, 1))
        return s

    def key(k, v):
        s.key(codes[k], v)

    def press(k):
        key(k, 1)
        key(k, 2)

    def release(k):
        key(k, 0)

    def tap(k):
        press(k)
        release(k)

    def combo(keys):
        for k in keys:
            press(k)
        for k in keys:
            release(k)
        s.dial_update(s.volume)

    def locked():
        assert s.mode == "locked" and prefs.Settings(path).locked
        assert not s.back_timer and not s.tasks
        assert "".join(s.t.draft) == "untouched"
        assert not s.send_live.called and not s.write.called and not s.voice.mock_calls

    s = screen()
    tap(UP)
    tap(ENTER)
    assert s.mode == "settings"
    tap(UP)
    assert s.settings.index == 2
    tap(RIGHT)
    assert s.settings.indicator
    press(ENTER)
    locked()
    combo([LEFT, UNDO])
    release(ENTER)
    s.dial_update(s.volume)
    locked()
    s = screen()
    locked()
    with patch("clocks.datetime") as clock:
        with (
            patch.object(s.settings, "wake", True),
            patch.object(s, "assistant", Mock(restricted=True, active=True, stage="Listening", words="private")),
            patch.object(s, "song", "private draft"),
            patch.object(s, "idle_track", side_effect=AssertionError("Locked display requested music")),
        ):
            for hour, style in ((6, 1), (7, 0), (18, 0), (19, 1)):
                now = clock.now.return_value = datetime(2026, 5, 15, hour, 34)
                plain = clocks.clock(now, style)
                locked_image = view.render(s)
                assert locked_image.size == (480, 320)
                # Compare the time, date, sky and edges outside the two lock controls.
                for rect in ((0, 68, 480, 244), (0, 0, 72, 320), (408, 0, 480, 320)):
                    assert locked_image.crop(rect) == plain.crop(rect)
                assert locked_image != plain
                s.assistant.words = "another private question"
                s.assistant.answer = "private reply"
                s.song = "another title"
                assert view.render(s) == locked_image
                s.assistant.stage = "Speaking"
                assert view.render(s) != locked_image
                s.assistant.stage = "Listening"
                assert clocks.idle() == plain
        print("PASS  Locked day and night clocks, isolated artwork and private content")
        rendered = s.frame().tobytes()
        s.t.insert("secret")
        assert s.frame().tobytes() == rendered
        s.t.draft = list("untouched")
        s.settings.indicator = False
        s.dial_update((13, False, 2))
        assert s.frame().tobytes() != rendered and not s.popup_until
    print("PASS  Settings, entry key guard, restart, private LCD and live dial")
    for volume in (None, (11, False, 2), (13, False, 3), (25, True, 4)):
        s.dial_update(volume)
        combo(chord)
        locked()
    s.dial_update((12, False, 5))
    for k in range(8):
        tap(k)
    for seq in (chord[:2], chord[1:], chord[::2], (*chord, RIGHT), (UP, *chord)):
        combo(seq)
        locked()
    for k in chord:
        press(k)
    s.dial_update(None)
    s.dial_update((12, False, 6))
    for k in chord:
        release(k)
    s.dial_update(s.volume)
    locked()
    for k in chord:
        press(k)
    for k in reversed(chord):
        release(k)
    s.dial_update((11, False, 7))
    locked()
    print(
        "PASS  Missing or wrong level, stale poll, partial, sequential and extra keys"
    )
    for order in permutations(chord):
        s = screen()
        s.dial_update((12, order[0] == UNDO, 8))
        for k in order:
            press(k)
            s.dial_update(s.volume)
            locked()
        for k in reversed(order):
            release(k)
            locked()
        s.dial_update(s.volume)
        assert (
            s.mode == "apps"
            and not s.held
            and not s.focus_settings
            and not prefs.Settings(path).locked
        )
        assert "".join(s.t.draft) == "untouched" and not s.back_timer
        assert (
            not s.tasks
            and not s.send_live.called
            and not s.write.called
            and not s.voice.mock_calls
        )
        s.mode = "menu"
        s.open_settings()
        tap(UP)
        tap(ENTER)
        locked()
    print(
        "PASS  All six key orders, muted dial, release suppression, no speech or terminal input"
    )


async def toggle(path):
    with (
        patch.object(desk, "UNLOCK_KEYS", frozenset(chord)),
        patch.object(desk, "UNLOCK_LEVEL", 12),
    ):
        s = Desk(server=Mock(), settings=prefs.Settings(path))
        s.paint = Mock()
        s.voice = Mock(pending=False)
        s.connected = True
        s.t.insert("untouched")
        s.dial_update((12, False, 0))
        for order in permutations(chord):
            s.mode = "terminal"
            for expected in ("locked", "apps"):
                for key in order:
                    s.key(codes[key], 1)
                for key in reversed(order):
                    s.key(codes[key], 0)
                assert s.mode == "locked"
                s.dial_update(s.volume)
                assert s.mode == expected and not s.held
                assert prefs.Settings(path).locked == (expected == "locked")
                assert not s.tasks and not s.lock_candidate
                assert "".join(s.t.draft) == "untouched"
        s.mode = "apps"
        white = Image.new("RGB", (480, 320), "white")
        with patch.object(desk.view, "render", return_value=white):
            for level in (100, 70, 30, 20):
                s.settings.level = level
                s.settings.save()
                before = path.read_bytes()
                awake = round(255 * level / 100)
                s.activity()
                s.last_input -= 55
                s.update_idle()
                assert not s.idle and s.frame().getpixel((0, 0)) == (awake,) * 3
                s.last_input -= 10
                s.update_idle()
                assert s.idle and s.frame().getpixel((0, 0)) == (min(awake, 76),) * 3
                s.assistant = Mock(active=True)
                assert s.frame().getpixel((0, 0)) == (awake,) * 3
                s.assistant = None
                s.key(codes[ENTER], 1)
                s.key(codes[ENTER], 0)
                assert s.mode == "apps" and not s.idle and not s.swallowed
                assert s.frame().getpixel((0, 0)) == (awake,) * 3
                assert path.read_bytes() == before
        print("PASS  Idle brightness cap, voice overlay, wake and saved brightness")
        s.open_settings()
        s.settings.index = 4
        s.settings_key(RIGHT)
        assert prefs.Settings(path).carousel
        s.mode = "apps"
        assert s.frame().size == (480, 320)
    print("PASS  Lock toggle, idle wake and launcher persistence")


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        run(Path(d) / "prefs.json")
        asyncio.run(toggle(Path(d) / "toggle.json"))
