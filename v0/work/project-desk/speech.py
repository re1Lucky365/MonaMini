"""On-device English dictation with short, isolated push-to-talk streams."""

import json
import sys
from array import array
from pathlib import Path

ROOT = Path.home() / ".local/share/mona-desk-voice"
TERMS = [
    "Mona",
    "Codex",
    "Claude",
    "GitHub",
    "SQLite",
    "Raspberry Pi",
    "TypeScript",
    "Next.js",
    "PostHog",
    "AirPlay",
    "Spotify",
    "Python",
    "JavaScript",
    "Git",
    "pull request",
    "new chat",
]


def load(labels=()):
    lib = (
        ROOT
        / "lib"
        / f"python{sys.version_info.major}.{sys.version_info.minor}"
        / "site-packages"
    )
    if not lib.is_dir():
        raise FileNotFoundError("Missing speech library")
    if str(lib) not in sys.path:
        sys.path.insert(0, str(lib))
    from moonshine_voice import ModelArch, Transcriber

    path = (
        ROOT
        / "models/download.moonshine.ai/model/medium-streaming-en/quantized_26_11_02"
    )
    model = Transcriber(path, ModelArch.MEDIUM_STREAMING, update_interval=1.0)
    # Project names come from the local config. No prompts or file contents.
    hints = [name.strip() for name in labels if 1 < len(name.strip()) <= 64]
    model.set_keyterms(list(dict.fromkeys([*TERMS, *hints])))
    return model


class Utterance:
    def __init__(self, model):
        self.lines = {}
        self.stream = model.create_stream()
        self.error = False
        self.stream.add_listener(self.event)
        self.stream.start()
        # A key-down can coincide with the first consonant. Give the voice
        # detector a quiet lead-in without opening the mic before TALK.
        self.stream.add_audio([0.0] * 2880, 16000)
        self.peak = 0

    def event(self, event):
        if hasattr(event, "line"):
            self.lines[event.line.line_id] = event.line.text.strip()
        if hasattr(event, "error"):
            self.error = True

    def text(self):
        return " ".join(t for t in self.lines.values() if t)

    def add(self, pcm):
        samples = array("h", pcm)
        # Lift quiet speech. Limit gain immediately on peaks, then let it
        # recover slowly to avoid pumping during gaps between words.
        self.peak = max(max(map(abs, samples), default=0), self.peak * 0.94)
        gain = min(9.0, max(1.0, 15000 / max(1, self.peak)))
        self.stream.add_audio([x * (gain / 32768.0) for x in samples], 16000)
        return self.text()

    def finish(self):
        # Flush the last syllable with 250 ms of silence, never post-release audio.
        self.stream.add_audio([0.0] * 4000, 16000)
        result = self.stream.stop()
        if result is None or self.error:
            raise RuntimeError("Speech recognition failed")
        for line in result.lines:
            self.lines[line.line_id] = line.text.strip()
        return self.text()

    def close(self):
        self.stream.remove_all_listeners()
        self.stream.close()


class VoskUtterance:
    """Use the same recording and replay path when Moonshine is unavailable."""

    def __init__(self, model):
        from vosk import KaldiRecognizer

        self.decoder = KaldiRecognizer(model, 16000)
        self.segments = []

    def add(self, pcm):
        if self.decoder.AcceptWaveform(pcm):
            self.segments.append(json.loads(self.decoder.Result()).get("text", ""))
            partial = ""
        else:
            partial = json.loads(self.decoder.PartialResult()).get("partial", "")
        return " ".join([*self.segments, partial]).strip()

    def finish(self):
        self.segments.append(json.loads(self.decoder.FinalResult()).get("text", ""))
        return " ".join(self.segments).strip()

    def close(self):
        self.decoder = None
