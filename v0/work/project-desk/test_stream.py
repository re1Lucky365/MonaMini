"""Exercise the full key-down through release path. Synthetic audio, no capture."""

import asyncio
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import speech
from desk import Desk, Voice, ev
from test_speech import sample


async def check():
    with tempfile.TemporaryDirectory() as d:
        s = Desk()
        s.mode = "terminal"
        s.t.open = True
        model = speech.load()
        s.voice = Voice(model, s)
        s.voice.target = "fixture"
        play = asyncio.create_subprocess_exec
        # Use a temporary raw file for the subprocess to avoid argument limits.
        audio = Path(d) / "fixture"

        async def from_file(*args, **kwargs):
            assert args[0] == "pw-record" and "fixture" in args
            return await play(
                sys.executable,
                "-c",
                "import sys,time;sys.stdout.buffer.write(open(sys.argv[1],'rb').read());sys.stdout.flush();time.sleep(8)",
                str(audio),
                **kwargs,
            )

        for text in ["Show me the main page", "What was Josh's Twitter account"]:
            audio.write_bytes(sample(text))
            with patch.object(asyncio, "create_subprocess_exec", side_effect=from_file):
                s.key(ev.KEY_4, 1)
                await asyncio.sleep(1.6)
                assert s.listening
                s.key(ev.KEY_4, 0)
                await asyncio.wait_for(s.voice.task, 10)
                assert (
                    s.mode == "terminal"
                    and not s.listening
                    and not s.t.pending
                    and s.t.draft
                )
                assert s.t.draft[-1].rstrip("?.").endswith(text), s.t.draft
        s.key(ev.KEY_3, 1)
        s.key(ev.KEY_3, 0)
        assert s.t.draft[-1].endswith("What was Josh's Twitter")
        assert s.frame().size == (480, 320)
        print("PASS · repeated streaming, release, exact draft and last-word backspace")
        model.close()
        await s.server.stop()


if __name__ == "__main__":
    asyncio.run(check())
