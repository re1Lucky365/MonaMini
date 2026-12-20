"""Synthetic fixtures only. Compare final text and capture-to-result delay."""

import io
import json
import re
import subprocess
import time
import wave

import talk

import speech


def sample(text):
    import numpy as np

    data = subprocess.check_output(
        ["espeak-ng", "-v", "en-gb", "-s", "156", "--stdout", text]
    )
    with wave.open(io.BytesIO(data)) as wav:
        pcm = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
        return (
            bytes(4800)
            + np.interp(
                np.arange(0, len(pcm), wav.getframerate() / 16000),
                np.arange(len(pcm)),
                pcm,
            )
            .astype("<i2")
            .tobytes()
            + bytes(4800)
        )


def errors(a, b):
    a = re.findall("[a-z0-9]+", a.lower())
    b = re.findall("[a-z0-9]+", b.lower())
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a):
        row = [i + 1]
        for j, y in enumerate(b):
            row.append(min(prev[j] + (x != y), row[-1] + 1, prev[j + 1] + 1))
        prev = row
    return prev[-1], len(a)


if __name__ == "__main__":
    talk.SetLogLevel(-1)
    model = speech.load()
    old = talk.Model(str(talk.MODEL))
    vtot = mtot = ntot = 0
    for phrase in (
        "Show me the main page",
        "What was Josh's Twitter account",
        "Open the project in Claude and change the background colour to pink",
        "Can you find all the contacts in my database",
        "Run the tests and fix the broken link in the navigation bar",
        "Please add a new button to the calendar",
    ):
        pcm = sample(phrase)
        rec = talk.KaldiRecognizer(old, 16000)
        vr = []
        for start in range(0, len(pcm), 3200):
            if rec.AcceptWaveform(pcm[start : start + 3200]):
                vr.append(json.loads(rec.Result())["text"])
        vr.append(json.loads(rec.FinalResult())["text"])
        text = " ".join(vr)
        u = speech.Utterance(model)
        began = time.monotonic()
        partials = set()
        for start in range(0, len(pcm), 3200):
            partials.add(u.add(pcm[start : start + 3200]))
        end = time.monotonic()
        new = u.finish()
        u.close()
        print(
            "Vosk:",
            text,
            "/ Moonshine:",
            new,
            "/ audio sec, compute sec, finalize sec, partials",
            round(len(pcm) / 32000, 2),
            round(time.monotonic() - began, 2),
            round(time.monotonic() - end, 2),
            len(partials) - 1,
            flush=True,
        )
        m, n = errors(phrase, new)
        mtot += m
        ntot += n
        vtot += errors(phrase, text)[0]
    print("Word errors Vosk", vtot, "Moonshine", mtot, "reference words", ntot)
