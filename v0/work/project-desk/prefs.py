"""Local LCD settings. Keep them independent of the projects and their agents."""

import json
import os
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile

PATH = Path.home() / ".config/mona-desk/display.json"
MINIMUM = 20
STEP = 10
DEFAULT = 70
IDLE_LIMIT = 30
VOLUME_SECONDS = 1.6


@lru_cache(maxsize=9)
def table(level):
    return [round(value * level / 100) for value in range(256)] * 3


class Settings:
    def __init__(self, path=PATH):
        self.path = path
        self.index = 0
        self.return_to = "home"
        self.level = DEFAULT
        self.indicator = True
        self.wake = False
        self.carousel = False
        self.locked = False
        self.error = False
        try:
            data = json.loads(path.read_text())
            level = data.get("brightness")
            if type(level) is int and level in range(MINIMUM, 101, STEP):
                self.level = level
            if type(data.get("indicator")) is bool:
                self.indicator = data["indicator"]
            self.wake = data.get("wake") is True
            self.carousel = data.get("carousel") is True
            self.locked = data.get("locked") is True
        except (OSError, ValueError, AttributeError):
            pass

    def save(self):
        tmp = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with NamedTemporaryFile("w", dir=self.path.parent, delete=False) as f:
                tmp = Path(f.name)
                json.dump(
                    {
                        "brightness": self.level,
                        "indicator": self.indicator,
                        "locked": self.locked,
                        "wake": self.wake,
                        "carousel": self.carousel,
                    },
                    f,
                )
                f.flush()
                os.fsync(f.fileno())
            tmp.replace(self.path)
            self.error = False
        except OSError:
            self.error = True
            if tmp:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass

    def adjust(self, right):
        if self.index == 0:
            self.level = max(MINIMUM, min(100, self.level + (STEP if right else -STEP)))
        elif self.index == 1:
            self.indicator = right
        elif self.index == 3:
            self.wake = right
        elif self.index == 4:
            self.carousel = right
        else:
            return
        self.save()

    def apply(self, image, *, idle=False):
        # Dim the clock without changing the user's saved brightness.
        level = min(self.level, IDLE_LIMIT) if idle else self.level
        return image if level == 100 else image.point(table(level))
