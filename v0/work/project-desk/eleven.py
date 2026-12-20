"""Optional ElevenLabs audio for verified hands-free questions only."""

import asyncio
import base64
import http.client
import json
import os
import re
import stat
from pathlib import Path

KEY = Path.home() / ".config/mona-desk/elevenlabs.key"
HOST = "api.elevenlabs.io"
SCRIBE = (
    f"wss://{HOST}/v1/speech-to-text/realtime?model_id=scribe_v3_live"
    "&audio_format=pcm_16000&language_code=en&commit_strategy=turn_prediction&end_of_turn_threshold=0.75"
)
JESSICA = "cgSgspJ2msm6clMCkdW9"
VOICE_SETTINGS = {
    "stability": 0.63,
    "similarity_boost": 0.6,
    "style": 0,
    "use_speaker_boost": False,
    "speed": 0.94,
}
RATE = 24000


def credential(path=KEY):
    """Opt in with a private file, never pass a secret to a project or child."""
    try:
        with os.fdopen(
            os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb"
        ) as f:
            s = os.fstat(f.fileno())
            if (
                not stat.S_ISREG(s.st_mode)
                or s.st_uid != os.getuid()
                or s.st_mode & 0o077
            ):
                return None
            key = f.read(256).strip()
            if re.fullmatch(rb"sk_[A-Za-z0-9_-]{27,145}", key):
                return key.decode("ascii")
    except OSError:
        pass
    return None


async def transcribe(key, chunks, partial):
    """Send post-wake PCM only. An empty chunk commits the single turn."""
    from websockets.asyncio.client import connect
    from websockets.exceptions import WebSocketException

    try:
        return await _stream(connect, key, chunks, partial)
    except (WebSocketException, ExceptionGroup) as exc:
        raise OSError("Recognition failed") from exc


async def _stream(connect, key, chunks, partial):

    class Direct(connect):
        def process_redirect(self, exc):
            # Do not forward the custom credential header to a redirect.
            return exc

    async with Direct(
        SCRIBE,
        additional_headers={"xi-api-key": key},
        proxy=None,
        compression=None,
        open_timeout=2,
        close_timeout=0.05,
        max_size=65536,
    ) as ws:

        async def send():
            while True:
                chunk = await chunks.get()
                await ws.send(
                    json.dumps(
                        {
                            "message_type": "input_audio_chunk",
                            "audio_base_64": base64.b64encode(
                                chunk or bytes(1600)
                            ).decode(),
                            "sample_rate": 16000,
                            "commit": not chunk,
                        }
                    )
                )
                if not chunk:
                    return

        async with asyncio.TaskGroup() as tasks:
            sender = tasks.create_task(send())
            async for raw in ws:
                event = json.loads(raw)
                kind = event.get("message_type")
                text = " ".join((event.get("text") or "").split())
                if kind == "partial_transcript":
                    if text:
                        partial(text)
                elif kind == "committed_transcript":
                    # The server may end the turn before the silence limit.
                    sender.cancel()
                    return text
                elif kind not in ("session_started", "warning"):
                    raise ValueError("Speech service error")
            raise ConnectionError("Speech service disconnected")


def audio(key, text):
    """Yield short PCM blocks. A fixed HTTPS origin, no proxy or redirects."""
    conn = http.client.HTTPSConnection(HOST, timeout=3)
    try:
        body = json.dumps(
            {
                "model_id": "eleven_flash_v2_5",
                "text": text,
                "voice_settings": VOICE_SETTINGS,
            }
        )
        conn.request(
            "POST",
            f"/v1/text-to-speech/{JESSICA}/stream?output_format=pcm_{RATE}",
            body,
            {"xi-api-key": key, "Content-Type": "application/json"},
        )
        with conn.getresponse() as reply:
            if (
                reply.status != 200
                or reply.getheader("Content-Type", "").split(";")[0] != "audio/pcm"
            ):
                raise OSError("Speech service unavailable")
            while part := reply.read(2400):
                yield part
    finally:
        conn.close()
