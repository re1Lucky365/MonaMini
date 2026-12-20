"""One volatile, mono TALK recording. Only the tester can start playback."""

import asyncio
import json
import time
from contextlib import suppress

RATE = 16000
BYTES_PER_SEC = RATE * 2


async def pico_node(output=False):
    direction = "Audio/Sink" if output else "Audio/Source"
    prefix = "alsa_output" if output else "alsa_input"
    proc = await asyncio.create_subprocess_exec(
        "pw-dump", stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL
    )
    try:
        raw, _ = await asyncio.wait_for(proc.communicate(), 3)
        for n in json.loads(raw):
            p = (n.get("info") or {}).get("props", {})
            name = p.get("node.name", "")
            if p.get("media.class") == direction and name.startswith(
                prefix + ".usb-Mona_Pico_2_Keypad_"
            ):
                return name
    except (ValueError, TimeoutError):
        pass
    finally:
        if proc.returncode is None:
            with suppress(ProcessLookupError):
                proc.kill()
            await proc.wait()


class Replay:
    def __init__(self):
        self.task = self.proc = None
        self.clear()

    def clear(self):
        self.stop()
        self.pcm = b""
        self.bars = ()
        self.error = ""

    def save(self, pcm):
        # Keep exactly the microphone signal, without decoder padding or gain.
        self.clear()
        self.pcm = bytes(pcm)
        samples = memoryview(self.pcm).cast("h")
        width = max(1, (len(samples) + 39) // 40)
        self.bars = tuple(
            max(map(abs, samples[i : i + width]), default=0)
            for i in range(0, len(samples), width)
        )

    @property
    def seconds(self):
        return len(self.pcm) / BYTES_PER_SEC

    @property
    def playing(self):
        return bool(self.task and not self.task.done() and not self.stopping)

    def stop(self):
        self.stopping = True
        self.started = None
        if self.proc and self.proc.returncode is None:
            with suppress(ProcessLookupError):
                self.proc.terminate()

    async def drain(self):
        self.stop()
        if self.task:
            await self.task

    def toggle(self, paint):
        if self.task and not self.task.done():
            self.stop()
        elif not self.pcm:
            self.error = "Hold TALK to record"
        else:
            self.error = ""
            self.stopping = False
            self.task = asyncio.create_task(self.play(paint))

    async def play(self, paint):
        try:
            sink = await pico_node(output=True)
            if self.stopping:
                return
            if not sink:
                self.error = "Pico speakers unavailable"
                return
            self.proc = await asyncio.create_subprocess_exec(
                "pw-play",
                "--raw",
                "--format",
                "s16",
                "--rate",
                str(RATE),
                "--channels",
                "1",
                "--latency",
                "20ms",
                "--target",
                sink,
                "-P",
                "{ node.dont-reconnect = true node.dont-fallback = true }",
                "-",
                stdin=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            if self.stopping:
                return
            self.started = time.monotonic()
            await asyncio.wait_for(self.proc.communicate(self.pcm), self.seconds + 3)
            if self.proc.returncode and not self.stopping:
                self.error = "Check Pico speakers"
        except (OSError, TimeoutError):
            if not self.stopping:
                self.error = "Playback unavailable"
        finally:
            if self.proc and self.proc.returncode is None:
                with suppress(ProcessLookupError):
                    self.proc.kill()
                await self.proc.wait()
            self.proc = None
            self.stopping = True
            self.started = None
            paint()
