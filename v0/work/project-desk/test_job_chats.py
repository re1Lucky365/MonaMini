"""Exercise session boundaries and research gates without a model or account."""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

import job_chats as jobs


async def verify():
    with (
        TemporaryDirectory() as td,
        patch.object(jobs.handsfree.engine, "HOME", Path(td)),
    ):
        sessions = Path(td) / ".codex" / "sessions"
        sessions.parent.mkdir(mode=0o700)
        assert "--bind" not in jobs.server_args(False)
        assert not sessions.exists()
        args = jobs.server_args(True)
        assert args.count("--bind") == 1
        i = args.index("--bind")
        assert args[i + 1 : i + 3] == [str(sessions)] * 2
        assert "features.shell_tool=false" in args
        assert "features.hooks=false" in args
        assert "--ephemeral" in jobs.handsfree.codex_args()
        sessions.rmdir()
        sessions.symlink_to(td)
        try:
            jobs.server_args(True)
        except RuntimeError:
            pass
        else:
            raise AssertionError("Unexpected sessions symlink accepted")

    client = AsyncMock()

    @asynccontextmanager
    async def fake(title):
        assert title == "Example"
        yield client, "run"

    async def replies(search, status):
        for key in ["another", "run"] if search else ["another"]:
            yield {
                "method": "item/completed",
                "params": {"threadId": key, "item": {"type": "webSearch"}},
            }
        yield {
            "method": "item/completed",
            "params": {
                "threadId": "run",
                "item": {"type": "agentMessage", "text": '{"ok": true}'},
            },
        }
        yield {
            "method": "turn/completed",
            "params": {"threadId": "run", "turn": {"status": status}},
        }

    schema = {"type": "object"}
    with patch.object(jobs, "conversation", fake):
        for search, status in (
            (True, "completed"),
            (False, "completed"),
            (True, "failed"),
        ):
            client.receive = lambda: replies(search, status)
            try:
                result = await jobs.research("dummy", schema, "Example")
            except RuntimeError:
                assert not search or status == "failed"
            else:
                assert search and status == "completed"
                assert result == ({"ok": True}, 1)
                assert client.send.call_args.kwargs["outputSchema"] == schema
    print(
        "PASS Job-only history, no shell tools, structured output, live search and completion required"
    )


if __name__ == "__main__":
    asyncio.run(verify())
