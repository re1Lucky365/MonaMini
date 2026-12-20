"""Read-only Gmail for approved accounts. Message reads require separate opt-in."""

import asyncio
import base64
import html
import json
import re
from pathlib import Path

CONFIG = Path.home() / ".config/mona-desk/inboxes.json"


def accounts(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_mode & 0o077:
        return {}
    links = json.loads(path.read_text())
    if not isinstance(links, dict) or len(links) > 4:
        return {}
    return {
        alias: link
        for alias, link in links.items()
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9 -]{0,26}", alias)
        and isinstance(link, str)
        and re.fullmatch(r"link_[A-Za-z0-9_-]+", link)
    }


async def unread(client, path=CONFIG):
    """Only count unread INBOX messages. Do not expose link IDs or accept a query."""
    links = accounts(path)
    if not links:
        raise ValueError("No inboxes configured")
    async with asyncio.timeout(20):
        await client.prepare(counts=True)
        if not client.thread:
            raise RuntimeError("No mail connection")
        totals = {}
        for number, (alias, link) in enumerate(links.items(), 3):
            try:
                await client.send(
                    "mcpServer/tool/call",
                    number,
                    threadId=client.thread,
                    server="codex_apps",
                    tool="gmail.list_labels",
                    arguments={"link_id": link, "label_names": ["INBOX"]},
                )
                result = await client.result(number)
                labels = (result.get("structuredContent") or {}).get("labels", [])
                count = next(
                    (x.get("messagesUnread") for x in labels if x.get("id") == "INBOX"),
                    None,
                )
                if result.get("isError") or type(count) is not int or count < 0:
                    raise ValueError("No inbox count")
                totals[alias] = count
            except (
                RuntimeError,
                ValueError,
                TypeError,
                KeyError,
                OSError,
                AttributeError,
            ):
                totals[alias] = None
        return {"unread": totals, "partial": None in totals.values()}


def body_text(payload):
    """Choose plain text over HTML and skip attachments. Never load remote content."""
    plain, markup = [], []
    parts = [payload]
    while parts:
        part = parts.pop()
        if part.get("filename"):
            continue
        parts.extend(reversed(part.get("parts") or []))
        mime = part.get("mime_type")
        body = part.get("body") or {}
        if body.get("attachment_id") or mime not in ("text/plain", "text/html"):
            continue
        text = body.get("content")
        if not text and body.get("base64_url_content"):
            text = base64.urlsafe_b64decode(body["base64_url_content"] + "===").decode(
                "utf-8", "replace"
            )
        if not text:
            continue
        if mime == "text/plain":
            plain.append(text)
        else:
            text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text)
            markup.append(html.unescape(re.sub(r"<[^>]*>", " ", text)))
    return " ".join(" ".join(plain or markup).split())


async def messages(client, name, args):
    links = accounts(CONFIG)
    if not links:
        raise ValueError("No inboxes configured")
    search = name == "mail_search"
    if search:
        if (
            set(args) != {"query"}
            or not isinstance(args["query"], str)
            or not 0 < len(args["query"]) <= 400
        ):
            raise ValueError("Expected a short Gmail search")
    elif (
        name != "mail_read"
        or set(args) != {"account", "message_id"}
        or args["account"] not in links
        or not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", args["message_id"])
    ):
        raise ValueError("Expected one message from a linked account")
    async with asyncio.timeout(24):
        await client.prepare(counts=True)
        if not client.thread:
            raise RuntimeError("No mail connection")
        if not search:
            await client.send(
                "mcpServer/tool/call",
                3,
                threadId=client.thread,
                server="codex_apps",
                tool="gmail.read_email",
                arguments={
                    "link_id": links[args["account"]],
                    "message_id": args["message_id"],
                },
            )
            reply = await client.result(3)
            if reply.get("isError"):
                raise RuntimeError("Message unavailable")
            data = reply["structuredContent"]
            text = body_text(data.get("payload") or {})
            return {
                "text": text[:9000] or data.get("snippet"),
                "partial": not text or len(text) > 9000,
            }
        hits = []
        partial = False
        for num, (alias, link) in enumerate(links.items(), 3):
            await client.send(
                "mcpServer/tool/call",
                num,
                threadId=client.thread,
                server="codex_apps",
                tool="gmail.search_emails",
                arguments={"link_id": link, "query": args["query"], "max_results": 5},
            )
            reply = await client.result(num)
            data = reply.get("structuredContent") or {}
            if reply.get("isError") or not isinstance(data.get("emails"), list):
                partial = True
                continue
            partial |= bool(data.get("next_page_token"))
            for item in data["emails"][:5]:
                hits.append(
                    {
                        "account": alias,
                        "message_id": item["id"],
                        "sender": item.get("from_"),
                        "time": item.get("email_ts"),
                        "subject": item.get("subject"),
                        "snippet": item.get("snippet"),
                    }
                )
        return {"messages": hits, "partial": partial}
