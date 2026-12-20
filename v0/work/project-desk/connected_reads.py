"""Bounded lookups for voice. Each entry names a single read operation, never a generic proxy."""

import asyncio
import json
import re
from urllib.parse import urlsplit

# Tool, short description, permitted input field and fixed arguments.
READS = {
    "drive_search": (
        "google_drive.search",
        "Find personal files and documents on Google Drive by keyword.",
        "query",
        {"topn": 5},
    ),
    "drive_read": (
        "google_drive.fetch",
        "Read a Google document found by drive_search, using its Google Drive or Docs URL.",
        "url",
        {},
    ),
    "contacts_search": (
        "google_contacts.search_contacts",
        "Find a person in Google Contacts by name.",
        "query",
        {"max_results": 5},
    ),
    "github_issues": (
        "github.search_issues",
        "Find GitHub issues using GitHub issue search syntax.",
        "query",
        {"topn": 5},
    ),
    "github_pulls": (
        "github.search_prs",
        "Find GitHub pull requests using GitHub search syntax.",
        "query",
        {"topn": 5},
    ),
    "github_code": (
        "github.search",
        "Search files on connected GitHub repositories using keywords.",
        "query",
        {"topn": 5},
    ),
    "github_repos": (
        "github.search_installed_repositories_v2",
        "Search linked GitHub repositories by name.",
        "query",
        {"limit": 5},
    ),
    "deployments": (
        "vercel.list_deployments",
        "Recent Vercel deployment status and history.",
        None,
        {"limit": 8},
    ),
    "pages_search": (
        "chatgpt_space.find_pages",
        "Search ChatGPT Pages by keyword.",
        "query",
        {"limit": 5},
    ),
    "pages_read": (
        "chatgpt_space.read_page",
        "Read a ChatGPT Page returned by pages_search.",
        "page_id",
        {},
    ),
    "sites_list": ("sites.list_sites", "List ChatGPT Sites.", None, {"limit": 10}),
    "schedules": (
        "automations.peek",
        "Look up scheduled ChatGPT automations.",
        None,
        {"include_recent_runs": False},
    ),
}
MAX_CHARS = 12000


def arguments(name, args):
    method, _, field, fixed = READS[name]
    if not isinstance(args, dict) or set(args) != ({field} if field else set()):
        raise ValueError("Unexpected field")
    if field:
        value = args[field]
        if (
            not isinstance(value, str)
            or not value.strip()
            or len(value) > 512
            or any(ord(c) < 32 for c in value)
        ):
            raise ValueError("Invalid search")
        if field == "url":
            url = urlsplit(value)
            if url.scheme != "https" or url.netloc not in {
                "drive.google.com",
                "docs.google.com",
            }:
                raise ValueError("Expected a Google Drive or Docs URL")
    return method, {**fixed, **args}


def compact(value):
    if isinstance(value, dict):
        return {
            k: compact(v)
            for k, v in value.items()
            if not re.search(
                r"secret|password|credential|token|api[_-]?key|authorization|cookie|headers|base64|link_id|environment|^env$|^_meta$",
                k,
                re.IGNORECASE,
            )
        }
    if isinstance(value, list):
        return [compact(v) for v in value[:30]]
    return value


async def read(client, name, args):
    method, params = arguments(name, args)
    async with asyncio.timeout(24):
        await client.prepare(counts=True)
        if not client.thread:
            raise RuntimeError("No app connection")
        # Verify the installed server still advertises the selected tool as a
        # non-destructive read. No writes or arbitrary tool names from speech.
        await client.send(
            "mcpServerStatus/list",
            3,
            serverName="codex_apps",
            detail="toolsAndAuthOnly",
            threadId=client.thread,
        )
        inventory = await client.result(3)
        tool = next(
            (
                s["tools"][method]
                for s in inventory["data"]
                if s["name"] == "codex_apps" and method in s["tools"]
            ),
            {},
        )
        hints = tool.get("annotations") or {}
        if (
            hints.get("readOnlyHint") is not True
            or hints.get("destructiveHint") is not False
            or hints.get("openWorldHint") is not False
        ):
            raise ValueError("Read unavailable")
        del inventory
        await client.send(
            "mcpServer/tool/call",
            4,
            threadId=client.thread,
            server="codex_apps",
            tool=method,
            arguments=params,
        )
        reply = await client.result(4)
        if reply.get("isError"):
            raise RuntimeError("Connector unavailable")
        content = reply.get("structuredContent")
        if content is None:
            content = [
                item["text"]
                for item in reply.get("content", [])
                if item.get("type") == "text"
            ]
            if not content:
                raise RuntimeError("No text response")
        value = json.dumps(compact(content), ensure_ascii=False)
        return {"data": value[:MAX_CHARS], "partial": len(value) > MAX_CHARS}
