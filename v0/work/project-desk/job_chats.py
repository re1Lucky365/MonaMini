"""Keep real job turns available through the SSH host without sharing the CLI profile."""

import asyncio
import json
import sys
from contextlib import asynccontextmanager

import handsfree


def server_args(save):
    # Reuse the empty work directory, read-only login and network-only model.
    # The explicit work tool has a different sandbox and no history mount.
    args = handsfree.codex_args()
    prefix = args[: args.index("codex")]
    if prefix[-1] != "--" or "--bind" in prefix:
        raise RuntimeError("Unexpected job sandbox")
    if save:
        sessions = handsfree.engine.HOME / ".codex" / "sessions"
        sessions.mkdir(mode=0o700, exist_ok=True)
        if sessions.resolve() != sessions:
            raise RuntimeError("Invalid sessions directory")
        prefix[-1:-1] = ["--bind", str(sessions), str(sessions)]
    return [
        *prefix,
        "codex",
        "app-server",
        "--stdio",
        *handsfree.NO_APPS,
        "-c",
        "features.shell_tool=false",
        "-c",
        "features.hooks=false",
        "-c",
        "features.memories=false",
    ]


async def _label(thread, title):
    # Publish the label in the host's normal index. Never resume a turn, run
    # a tool, or copy a transcript into the project to make it discoverable.
    c = handsfree.WarmCodex()
    c.proc = await asyncio.create_subprocess_exec(
        str(handsfree.engine.BIN / "codex"),
        "app-server",
        "--stdio",
        *handsfree.NO_APPS,
        "-c",
        "features.hooks=false",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        limit=2**24,
    )
    try:
        await initialize(c)
        await c.send("thread/read", 2, threadId=thread, includeTurns=False)
        if (await c.result(2))["thread"]["id"] != thread:
            raise RuntimeError("Wrong thread")
        await c.send("thread/name/set", 3, threadId=thread, name=title)
        await c.result(3)
    finally:
        await c.close()


async def initialize(c):
    await c.send(
        "initialize",
        1,
        capabilities={"experimentalApi": True},
        clientInfo={"name": "desk_jobs", "title": "Desk jobs", "version": "1"},
    )
    await c.result(1)
    await c.send("initialized")


@asynccontextmanager
async def conversation(title, tools=None):
    """Use a fresh thread per run. Tests without a title stay ephemeral."""
    c = handsfree.WarmCodex()
    thread = None
    c.proc = await asyncio.create_subprocess_exec(
        *server_args(bool(title)),
        env={},
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        limit=2**24,
    )
    try:
        await initialize(c)
        await c.send(
            "thread/start",
            2,
            cwd=str(handsfree.engine.ROOT),
            ephemeral=not title,
            historyMode="legacy",
            model=handsfree.MODEL,
            sandbox="read-only",
            approvalPolicy="never",
            config={
                "web_search": "live",
                "features": {"shell_tool": False, "apps": False, "plugins": False},
                "apps": {"_default": {"enabled": False}},
            },
            dynamicTools=tools or [],
        )
        thread = (await c.result(2))["thread"]["id"]
        yield c, thread
    finally:
        # Allow Codex to flush the transcript before the namespace goes away.
        try:
            c.proc.stdin.close()
            await asyncio.wait_for(c.proc.communicate(), 5)
        except (OSError, TimeoutError):
            pass
        finally:
            await c.close()
        if title and thread:
            try:
                await asyncio.wait_for(_label(thread, title), 15)
            except Exception as exc:
                # A cosmetic failure must never retry a Gmail or calendar job.
                print("Could not label job chat:", type(exc).__name__, file=sys.stderr)


async def research(prompt, schema, title):
    """Keep the structured output and live-search requirement of the sweep."""
    async with conversation(title) as (client, thread):
        await client.send(
            "turn/start",
            3,
            threadId=thread,
            effort="medium",
            outputSchema=schema,
            input=[{"type": "text", "text": prompt}],
        )
        answer = None
        searches = 0
        async for event in client.receive():
            op = event.get("method")
            data = event.get("params") or {}
            if data.get("threadId") != thread:
                continue
            if op == "item/completed":
                item = data["item"]
                if item["type"] == "webSearch":
                    searches += 1
                if item["type"] == "agentMessage" and item.get("phase") != "commentary":
                    answer = item["text"]
            if op == "turn/completed":
                if data["turn"]["status"] != "completed" or not answer or not searches:
                    raise RuntimeError("Missing live research")
                return json.loads(answer), searches
    raise RuntimeError("Codex closed without research")
