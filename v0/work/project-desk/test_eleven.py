"""Offline tests. No cloud requests, microphone access or live credentials."""

import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, patch

import eleven
import handsfree as h


def reader(*blocks):
    stream = asyncio.StreamReader()
    stream.feed_data(b"".join(blocks))
    stream.feed_eof()
    return stream


async def check():
    with tempfile.TemporaryDirectory() as folder:
        key = Path(folder) / "test"
        assert eleven.credential(key) is None
        key.write_text("sk_" + "a" * 40)
        key.chmod(0o644)
        assert eleven.credential(key) is None
        key.chmod(0o600)
        assert eleven.credential(key) == key.read_text()
        link = key.with_suffix(".link")
        link.symlink_to(key)
        assert eleven.credential(link) is None

    # A quiet signal gets up to 4.5x at the input. Loud peaks must neither
    # clip nor wrap around. The trigger itself must not raise the noise floor.
    assert h.voice_threshold([200] * 20 + [2900] * 8) == 320
    assert h.voice_threshold([0] * 25) == 45
    for level in (180, 32767):
        pcm = h.array("h", [level, -level] * 800).tobytes()
        mic = h.VoiceInput(reader(pcm))
        data = h.array("h", await mic.readexactly(h.BLOCK))
        assert min(data[::2]) > 0 and max(data[1::2]) < 0
        assert max(map(abs, data)) < 32767
        if level == 180:
            assert 775 < h.signal_level(data) < 820

    wake = b"W" * h.BLOCK
    quiet = bytes(h.BLOCK)
    voiced = b"V" * h.BLOCK
    partials = []

    # A steady background hum below the measured gate is not a follow-up.
    steady = h.array("h", [300, -300] * 800).tobytes()
    with patch.object(eleven, "transcribe", AsyncMock()) as stt:
        assert await h.followup_capture(
            reader(steady * (h.REPLY_SECONDS * 10)), None, partials.append, "test", 480
        ) is None
        stt.assert_not_awaited()

    async def record(*blocks):
        return await h.cloud_capture(
            reader(*blocks), [wake], 35, None, None, partials.append, "test"
        )

    async def mock_service(key, queue, partial):
        assert key == "test"
        audio = bytearray()
        while block := await queue.get():
            audio.extend(block)
        assert wake not in audio and audio.startswith(voiced)
        partial("What time")
        return "What time is it?"

    with (
        patch.object(h, "verify_wake") as gate,
        patch.object(eleven, "transcribe", side_effect=mock_service) as service,
    ):
        gate.return_value = None
        assert await record(voiced * 6) is None
        gate.return_value = h.BLOCK * 2
        assert await record(quiet * 38) is None
        service.assert_not_called()
        assert partials == [""]
        partials.clear()
        assert await record(wake, voiced * 3, quiet * 8) == "What time is it?"
        assert partials == ["", "What time"]
        service.assert_called_once()
        # The question may have finished by the time local verification ends.
        gate.return_value = h.BLOCK
        assert (
            await h.cloud_capture(
                reader(voiced, quiet * 8),
                [wake, voiced * 2],
                35,
                None,
                None,
                partials.append,
                "test",
            )
            == "What time is it?"
        )
        assert service.await_count == 2
        gate.return_value = h.BLOCK * 2
        service.side_effect = OSError()
        with patch.object(h, "decode_local", return_value="local") as fallback:
            assert await record(wake, voiced * 3, quiet * 8) == "local"
            fallback.assert_called_once()

        started, closed = asyncio.Event(), asyncio.Event()

        async def hang(*args):
            try:
                started.set()
                await asyncio.Event().wait()
            finally:
                closed.set()

        service.side_effect = hang
        live = asyncio.StreamReader()
        live.feed_data(wake + voiced * 3)
        task = asyncio.create_task(
            h.cloud_capture(live, [wake], 35, None, None, partials.append, "test")
        )
        await asyncio.wait_for(started.wait(), 1)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        assert closed.is_set()

    speaker = h.Speaker()
    speaker.play = AsyncMock()
    with (
        patch.object(h.replay, "pico_node", AsyncMock(return_value="test")),
        patch.object(eleven, "credential", return_value="test"),
        patch.object(eleven, "audio") as generate,
        patch.object(speaker, "render", return_value=(b"local", 22050)) as render,
    ):
        generate.return_value = iter_audio()
        await speaker.say("Twelve.")
        speaker.play.assert_awaited_once_with(
            "test", "s16", 24000, b"audio", generate.return_value
        )
        render.assert_not_called()
        generate.return_value = iter_audio(fail=True)
        await speaker.say("Twelve.")
        speaker.play.assert_awaited_with("test", "f32", 22050, b"local")
        render.assert_called_once()
    print("PASS  Key permissions, wake gate, trim, cancel, stream and local fallback")


def iter_audio(fail=False):
    if fail:
        raise OSError
    yield b"audio"


if __name__ == "__main__":
    asyncio.run(check())
