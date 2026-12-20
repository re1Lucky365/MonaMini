"""Test two-stage wake recognition with synthetic clips and no network or mic."""

import asyncio
from unittest.mock import AsyncMock, patch

import talk

import eleven
import engine
import handsfree
import speech
from test_speech import sample


async def check():
    talk.SetLogLevel(-1)
    vosk = talk.Model(str(talk.MODEL))
    moonshine = speech.load([label for _, label in engine.PROJECTS[1:]])
    try:
        for text, expected in (
            ("Hey Mona what time is it", "time"),
            ("Hey Mona|how many contacts do I have", "contacts"),
            ("Hey Mona tell me a joke", "joke"),
            ("Hey Mona", None),
            ("Hey mother", None),
            ("Hey Google", None),
            ("Hey Nina", None),
            ("Hello Mona", None),
            ("Hey there", None),
            ("Play some music", None),
        ):
            # One second between separately spoken phrases, as after a wake.
            data = bytes(32000).join(sample(p) for p in text.split("|"))
            reader = asyncio.StreamReader()
            reader.feed_data(bytes(38400) + data + bytes(152000))
            reader.feed_eof()
            reader = handsfree.VoiceInput(reader)
            try:
                seed, level = await handsfree.detect(reader, vosk)
            except asyncio.IncompleteReadError:
                result = None
            else:
                result = await handsfree.capture(
                    reader, seed, level, moonshine, lambda _: None
                )
            if expected:
                assert result and expected in result.lower(), (text, result)
            else:
                assert not result, (text, result)

            # Repeat with the cloud gate and a mock. No real key or socket.
            reader = asyncio.StreamReader()
            reader.feed_data(bytes(38400) + data + bytes(152000))
            reader.feed_eof()
            reader = handsfree.VoiceInput(reader)
            with patch.object(
                eleven, "transcribe", AsyncMock(return_value="ok")
            ) as service:
                try:
                    seed, level = await handsfree.detect(reader, vosk)
                except asyncio.IncompleteReadError:
                    assert not expected
                    continue
                result = await handsfree.cloud_capture(
                    reader, seed, level, vosk, moonshine, lambda _: None, "fixture"
                )
                if expected:
                    assert result == "ok", text
                    service.assert_awaited_once()
                else:
                    service.assert_not_called()
        print("PASS  Joined and paused questions, wake alone and near misses")
    finally:
        moonshine.close()


if __name__ == "__main__":
    asyncio.run(check())
