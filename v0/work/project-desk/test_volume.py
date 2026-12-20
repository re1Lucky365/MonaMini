"""Power-cycle the volume tracker in isolation, without changing live audio."""

import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from volume import Position, Volume


def check(path):
    mixer = Mock()
    live = Volume(path, mixer)
    assert live.update((13, False, 80)) == (13, False, 80)
    mixer.assert_called_once_with(48)
    assert path.stat().st_mode & 0o077 == 0
    saved = path.stat().st_ino
    for _ in range(10):
        live.update((13, False, 80))
    assert path.stat().st_ino == saved and mixer.call_count == 1
    for level in range(1, 26):
        # A fresh installation learns the actual setting. Removing all power
        # resets the Pico to 25 and the counter to zero, including repeatedly.
        path.unlink()
        Volume(path, mixer).update((level, False, 65))
        for _ in range(3):
            start = Volume(path, mixer)
            assert start.update((25, False, 0)) == (level, False, 0)
            assert mixer.call_args.args == (2 * (level - 1),)
        # Mute toggles do not count as clicks at the mechanical limit.
        assert start.update((25, True, 1)) == (level, True, 1)
        assert start.update((25, False, 2)) == (level, False, 2)
        for i in range(1, 26):
            assert start.update((25, False, i + 2))[0] == min(level + i, 25)
        assert mixer.call_args.args == (48,)
    print("PASS  All 25 levels, repeated cold starts, no idle writes, mute, full gain")

    path.unlink()
    Volume(path, mixer).update((10, False, 63))
    live = Volume(path, mixer)
    assert live.update((22, False, 3)) == (7, False, 3)
    assert mixer.call_args.args == (18,)
    live = Volume(path, mixer)  # Desk restarted, the Pico stayed powered.
    assert live.update((22, False, 3)) == (7, False, 3)
    assert mixer.call_args.args == (18,)
    assert live.update((25, False, 9)) == (13, False, 9)
    assert mixer.call_args.args == (24,)
    assert live.update((13, False, 21)) == (1, False, 21)
    assert live.update((12, False, 22)) == (1, False, 22)
    assert live.update((13, False, 23)) == (2, False, 23)
    assert live.update((1, False, 35)) == (1, False, 35)
    assert mixer.call_args.args == (48,)
    assert live.update((25, False, 59)) == (25, False, 59)
    print("PASS  Early turns, warm restart, batched turns, lower stop and reverse")

    path.write_text('{"level":')
    assert Volume(path, mixer).update((25, False, 0))[0] == 1
    assert mixer.call_args.args == (0,)
    old = path.read_bytes()
    for failure in ("mixer", "write"):
        live = Volume(path, mixer)
        mixer.side_effect = OSError if failure == "mixer" else None
        with patch.object(Path, "replace", side_effect=OSError):
            try:
                with patch("volume.log.warning") as warning:
                    assert live.update((25, False, 1)) == (2, False, 1)
                    warning.assert_called_once()
            except OSError:
                assert failure == "mixer"
            else:
                assert failure == "write"
        assert old == path.read_bytes()
        assert list(path.parent.iterdir()) == [path]
    assert Position.load(path).level == 1
    print("PASS  Corrupt data, mixer failure and interrupted atomic save")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        check(Path(root) / "volume.json")
