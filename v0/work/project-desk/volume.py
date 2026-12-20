"""Remember the effective dial level on Mona's original read-only Pico 2."""

import json
import logging
import os
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

STATE = Path.home() / ".config/mona-desk/volume.json"
CONTROL = "name=PCM Playback Volume,index=1"
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Position:
    raw: int
    muted: bool
    turns: int
    level: int

    @property
    def trim(self):
        # The USB master adds to the Pico gain, at 1 dB per mixer step.
        return 48 - 2 * (self.raw - self.level)

    def move(self, raw, muted, turns):
        old = self
        if turns < old.turns or turns == 0:
            # After power loss the Pico starts at 25. Account for turns made
            # before the Pi finished booting, without treating 25 as a turn.
            old = Position(25, False, 0, self.level)
        delta = raw - old.raw
        # At the upper stop the hardware still counts clockwise clicks. Count
        # those towards clearing the offset, excluding any mute button press.
        if raw == 25:
            clicks = turns - old.turns - int(muted != old.muted)
            delta = max(delta, clicks)
        level = min(raw, max(1, old.level + delta))
        return Position(raw, muted, turns, level)

    @classmethod
    def load(cls, path):
        try:
            p = cls(**json.loads(path.read_text()))
            if (
                type(p.muted) is bool
                and type(p.turns) is int
                and 0 <= p.turns < 2**32
                and type(p.raw) is int
                and type(p.level) is int
                and 1 <= p.level <= p.raw <= 25
            ):
                return p
        except FileNotFoundError:
            return None
        except (ValueError, TypeError):
            pass
        # A corrupt record must not turn a cold start into maximum volume.
        return cls(25, False, 0, 1)

    def save(self, path):
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            try:
                json.dump(asdict(self), f)
                f.flush()
                os.fsync(f.fileno())
                tmp.replace(path)
                directory = os.open(path.parent, os.O_DIRECTORY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
            finally:
                tmp.unlink(missing_ok=True)


def set_master(value):
    # The normal system volume (PCM index 0), mute and mic are independent.
    if (
        not 0 <= value <= 48
        or Path("/proc/asound/Keypad/usbid").read_text().strip() != "cafe:4004"
    ):
        raise OSError("Unexpected Pico mixer")
    try:
        result = subprocess.run(
            ["amixer", "-c", "Keypad", "cset", CONTROL, str(value)],
            check=True,
            timeout=1,
            capture_output=True,
            text=True,
        )
    except subprocess.SubprocessError as exc:
        raise OSError("Pico mixer unavailable") from exc
    if f"  : values={value}" not in result.stdout.splitlines():
        raise OSError("Pico mixer value was not applied")


class Volume:
    def __init__(self, path=STATE, apply=set_master):
        self.path, self.apply = path, apply
        self.position = Position.load(path)
        self.applied = None

    def update(self, sample):
        raw, muted, turns = sample
        if self.position is None:
            current = Position(raw, muted, turns, raw)
        else:
            current = self.position.move(raw, muted, turns)
        if self.applied != current.trim:
            self.apply(current.trim)
            self.applied = current.trim
        if current != self.position:
            self.position = current
            try:
                current.save(self.path)
            except OSError as exc:
                # A full SD card must not disable the dial or keypad unlock.
                log.warning("Could not save speaker level: %s", exc)
        return current.level, muted, turns
