"""Synthetic quiet speech cut near both ends to model tight TALK timing."""

import engine
import speech
from test_speech import errors, sample

PHRASES = (
    "Start a new chat",
    "Undo",
    "Switch to Codex",
    "Check the GitHub repository",
    "Open the settings",
    "Go back",
    "Show me the main page",
    "Show me the pull requests",
    "Turn up the volume",
    "Open the project in Claude",
    "Check the status",
    "How many contacts are in my database",
    "Open PostHog",
    "Add a button",
    "Run the tests and fix the broken link in the navigation bar",
)


def clipped(text, level):
    import numpy as np

    signal = np.frombuffer(sample(text), dtype="<i2").astype("float32") / 32768
    active = np.nonzero(abs(signal) > 0.003)[0]
    signal = signal[max(0, active[0] - 64) : active[-1] + 65]
    return (signal * level * 32768).astype("<i2").tobytes()


def decode(model, pcm):
    clip = speech.Utterance(model)
    try:
        for start in range(0, len(pcm), 3200):
            clip.add(pcm[start : start + 3200])
        return clip.finish()
    finally:
        clip.close()


if __name__ == "__main__":
    model = speech.load([label for _, label in engine.PROJECTS[1:]])
    try:
        edits = count = 0
        for i, text in enumerate(PHRASES):
            pcm = clipped(text, (0.012, 0.04, 0.2, 0.5)[i % 4])
            distance, words = errors(text, decode(model, pcm))
            edits += distance
            count += words
        print(len(PHRASES), "commands,", edits, "word errors in", count, "words")
        for chunks in (1, 4, 10, 24):
            assert not decode(model, bytes(3200 * chunks))
        print("PASS  Silent input")
    finally:
        model.close()
