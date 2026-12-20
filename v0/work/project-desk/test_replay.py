"""Exercise recording, privacy and replay without touching any audio devices."""

import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import prefs
import replay
from desk import BACK, ENTER, KEYS, LEFT, TALK, UNDO, Desk, Voice


class FakePipe:
    def __init__(self, audio=None):
        self.returncode = None
        self.finished = asyncio.Event()
        self.stdout = asyncio.StreamReader()
        self.payload = None
        if audio is not None:
            self.stdout.feed_data(audio)

    def terminate(self):
        self.returncode = -15
        self.stdout.feed_eof()
        self.finished.set()

    async def communicate(self, data=None):
        self.payload = data
        await self.finished.wait()

    async def wait(self):
        await self.finished.wait()


async def check(path):
    s = Desk(server=Mock(), settings=prefs.Settings(path))
    s.connected = True
    s.voice = Voice(Mock(), s)
    s.voice.target = "fake-mic"
    s.t.insert("untouched")
    pcm = b"\x1c\x03" * 2350  # includes a partial final block
    pipes = []

    async def spawn(command, *args, **kwargs):
        assert command in ("pw-record", "pw-play")
        if command == "pw-play":
            assert args[args.index("--target") + 1] == "fake-speaker"
            assert args[-1] == "-" and kwargs["stdin"] == asyncio.subprocess.PIPE
        p = FakePipe(pcm if command == "pw-record" else None)
        pipes.append(p)
        return p

    def key(k, value):
        code = next(c for c in KEYS if KEYS[c] == k)
        s.key(code, value)
        s.key(code, value)
        s.key(code, 2)

    def tap(k):
        key(k, 1)
        key(k, 0)

    async def until(check):
        async with asyncio.timeout(2):
            while not check():
                await asyncio.sleep(0.01)

    async def record(cancel=False):
        key(TALK, 1)
        await until(lambda: s.live == "one")
        if cancel:
            tap(UNDO)
        key(TALK, 0)
        await asyncio.wait_for(s.voice.task, 2)

    decoder = Mock()
    decoder.add.return_value = "one"
    decoder.finish.return_value = "one two"
    target = AsyncMock(return_value="fake-speaker")
    with (
        patch.object(asyncio, "create_subprocess_exec", spawn),
        patch.object(replay, "pico_node", target),
        patch("speech.Utterance", return_value=decoder),
        patch("speech.VoskUtterance", return_value=decoder) as vosk,
    ):
        tap(BACK)
        tap(ENTER)
        assert s.mode == "test" and not pipes and s.replay.error
        await record()
        assert s.replay.pcm == pcm and list(s.history) == ["one two"]
        assert s.frame().size == (480, 320)
        tap(ENTER)
        await until(lambda: s.replay.started)
        assert pipes[-1].payload == pcm
        tap(ENTER)
        await s.replay.task
        assert not s.replay.playing and not s.replay.error
        assert "".join(s.t.draft) == "untouched"
        tap(UNDO)
        assert list(s.history) == ["one"] and s.replay.pcm == pcm
        tap(ENTER)
        await until(lambda: s.replay.playing)
        tap(BACK)
        await s.replay.task
        assert s.mode == "apps" and not s.replay.playing
        tap(BACK)
        tap(LEFT)
        assert not s.replay.pcm and list(s.history) == ["one"]
        await record(cancel=True)
        assert not s.replay.pcm and not s.live
        s.voice.model = object()
        decoder.finish.return_value = ""
        await record()
        assert vosk.called and s.replay.pcm == pcm
        target.return_value = None
        count = len(pipes)
        tap(ENTER)
        await s.replay.task
        assert len(pipes) == count and s.replay.error
        target.return_value = "fake-speaker"
        tap(ENTER)
        await until(lambda: s.replay.started)
        await record()
        assert not s.replay.playing and s.replay.pcm == pcm
        await s.voice.disconnect()
        assert not s.replay.pcm and not s.replay.bars
        s.replay.save(pcm)
        tap(BACK)
        s.open_settings()
        s.settings.index = 2
        tap(ENTER)
        assert s.mode == "locked" and not s.replay.pcm
        print(
            "PASS  TALK, replay, stop, cancel, clear, fallback, no sink, lock and disconnect"
        )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        asyncio.run(check(Path(folder) / "display.json"))
