"""Single-key Morse input with explicit word spacing for command lines."""

import string
import time

DASH = 0.25
GAP = 0.65
LETTERS = dict(
    zip(
        string.ascii_lowercase,
        [
            ".-",
            "-...",
            "-.-.",
            "-..",
            ".",
            "..-.",
            "--.",
            "....",
            "..",
            ".---",
            "-.-",
            ".-..",
            "--",
            "-.",
            "---",
            ".--.",
            "--.-",
            ".-.",
            "...",
            "-",
            "..-",
            "...-",
            ".--",
            "-..-",
            "-.--",
            "--..",
        ],
        strict=True,
    )
)
SYMBOLS = dict(
    zip(
        "0123456789.,?!/-_:@=+'()&\"",
        [
            "-----",
            ".----",
            "..---",
            "...--",
            "....-",
            ".....",
            "-....",
            "--...",
            "---..",
            "----.",
            ".-.-.-",
            "--..--",
            "..--..",
            "-.-.--",
            "-..-.",
            "-....-",
            "..--.-",
            "---...",
            ".--.-.",
            "-...-",
            ".-.-.",
            ".----.",
            "-.--.",
            "-.--.-",
            ".-...",
            ".-..-.",
        ],
        strict=True,
    )
)
DECODE = {v: k for k, v in (LETTERS | SYMBOLS).items()}


class Morse:
    def __init__(self):
        self.upper = False
        self.numbers = False
        self.chart = False
        self.talk_start = None
        self.right_start = None
        self.reset()

    def reset(self):
        self.start = None
        self.code = ""
        self.due = None
        self.long = False
        self.invalid = False

    @property
    def marks(self):
        return self.code + ("" if self.start is None else "-" if self.long else ".")

    def letter(self):
        text = DECODE.get(self.marks, "")
        return text.upper() if self.upper else text

    def commit(self, emit):
        if self.start is not None:
            return False
        if self.code:
            text = self.letter()
            self.due = None
            if not text:
                self.invalid = True
                return False
            emit(text)
        self.reset()
        return True

    def advance(self, emit, now):
        if (
            self.talk_start is not None
            and not self.chart
            and now - self.talk_start > 0.45
        ):
            self.chart = True
            return True
        if self.start is not None and not self.long and now - self.start >= DASH:
            self.long = True
            return True
        if self.due is not None and now >= self.due:
            self.commit(emit)
            return True
        return False

    def press(self, emit, now):
        self.advance(emit, now)
        if self.start is None and len(self.code) < 6:
            self.start = now
            self.due = None
            self.long = self.invalid = False

    def release(self, now):
        if self.start is None:
            return
        self.code += "-" if now - self.start >= DASH else "."
        self.start = None
        self.due = now + GAP

    def back(self):
        if self.code:
            self.code = self.code[:-1]
            self.due = None
            self.invalid = False

    def change(self, emit, down):
        now = time.monotonic()
        if down:
            self.press(emit, now)
        else:
            self.release(now)
