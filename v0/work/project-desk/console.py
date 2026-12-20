"""A private tmux server per Desk lifetime, with one native PTY per project/tool."""

import asyncio
import os
import re
import shlex
import tempfile
from pathlib import Path

import engine

COLS, ROWS = 60, 19
NAV = (
    "Up",
    "Down",
    "Left",
    "Right",
    "Enter",
    "Escape",
    "C-c",
    "C-d",
    "Tab",
    "BTab",
    "BSpace",
    "PageUp",
    "PageDown",
    "C-u",
    "C-w",
    "C-l",
    "Home",
    "End",
)


def is_menu(raw):
    """Classify visible CLI selection lists without inspecting saved chats."""
    rows = [
        r.strip()
        for r in re.sub(r"\x1b\[[0-9;:]*m", "", raw).replace("\xa0", " ").splitlines()
    ]
    choices = [r[1:].strip() for r in rows if r.startswith(("›", "❯"))]
    if any(re.match(r"\d+[.)]\s", row) for row in choices):
        return True
    if any(re.match(r"/[\w-]+\s{2,}\S", row) for row in choices):
        return True
    if choices and sum(bool(re.match(r"/[\w-]+\s", row)) for row in rows) >= 2:
        return True
    hints = " ".join(rows[-5:]).lower()
    # Status and help dialogs can have only tabs and an Escape footer.
    # A running agent also shows "esc to interrupt", which is not a menu.
    if re.search(r"\besc(?: to)? (?:close|back|cancel|dismiss|exit)\b", hints):
        return True
    return "esc" in hints and any(
        x in hints
        for x in (
            "enter select",
            "enter to select",
            "enter confirm",
            "enter to confirm",
            "↑/↓",
            "↑↓",
            "to navigate",
        )
    )


class Pane:
    def __init__(self, i, a):
        self.i = i
        self.agent = a
        self.name = f"desk{i}_{a}"
        self.target = self.name + ":0.0"
        self.open = False
        self.launching = False
        self.draft = []
        self.cursor = 0
        self.note = ""
        self.offset = 0
        self.history_size = 0
        self.alternate = False
        self.mouse = False
        self.native = False
        self.menu = False
        self.direct_words = []
        self.direct_lock = asyncio.Lock()
        self.frame = ()
        self.pending = False

    @property
    def selecting(self):
        return self.native or self.menu

    def typed(self, char):
        # Only keep lengths for Undo, never another copy of typed commands.
        if char == " ":
            self.direct_words.append(0)
        elif self.direct_words:
            self.direct_words[-1] += 1
        else:
            self.direct_words.append(1)

    def erased(self, word=False):
        if word:
            while self.direct_words and not self.direct_words[-1]:
                self.direct_words.pop()
            if self.direct_words:
                self.direct_words.pop()
        elif self.direct_words:
            if self.direct_words[-1]:
                self.direct_words[-1] -= 1
            if self.direct_words[-1] == 0:
                self.direct_words.pop()

    def insert(self, text):
        value = "".join(self.draft)
        self.cursor = max(0, min(len(value), self.cursor))
        value = value[: self.cursor] + text + value[self.cursor :]
        self.cursor += len(text)
        self.draft = [value] if value else []
        self.note = ""

    def erase(self, word=False):
        value = "".join(self.draft)
        if word:
            # Undo always removes the last word, even after scrolling a draft.
            self.cursor = len(value)
        before = value[: self.cursor]
        if not before:
            return
        if word:
            prefix = before.rstrip().rsplit(None, 1)
            before = prefix[0] if len(prefix) > 1 else ""
        else:
            before = before[:-1]
        value = before + value[self.cursor :]
        self.draft = [value] if value else []
        self.cursor = len(before)

    def clear(self):
        self.draft = []
        self.cursor = 0


class Server:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory(
            prefix="mona-pty-", dir=os.environ.get("XDG_RUNTIME_DIR") or None
        )
        self.socket = str(Path(self.tmp.name) / "desk.sock")
        self.mutex = asyncio.Lock()
        self.control_lock = asyncio.Lock()
        self.control = None
        self.environment = {
            "HOME": str(engine.HOME),
            "PATH": "/usr/bin:/bin",
            "LANG": "C.UTF-8",
            "TERM": "xterm-256color",
        }

    async def disconnect(self):
        proc, self.control = self.control, None
        if proc is not None:
            if proc.returncode is None:
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
            await proc.wait()

    async def response(self):
        """Read one command block. Ignore asynchronous tmux notifications."""
        reader = self.control.stdout
        while line := await reader.readline():
            if line.startswith(b"%begin "):
                suffix = line[6:]
                break
        else:
            raise EOFError
        chunks = []
        while line := await reader.readline():
            if line == b"%end" + suffix:
                return b"".join(chunks).decode("utf8", "replace")
            if line == b"%error" + suffix:
                return None
            chunks.append(line)
        raise EOFError

    async def fast_tm(self, *argv):
        # Only targets generated by Pane, NAV constants and hex key codes
        # enter the control protocol. Drafts and launch commands never do.
        async with self.control_lock:
            sent = False
            try:
                async with asyncio.timeout(1):
                    if self.control is None or self.control.returncode is not None:
                        target = argv[argv.index("-t") + 1].split(":")[0]
                        self.control = await asyncio.create_subprocess_exec(
                            "/usr/bin/tmux",
                            "-u",
                            "-f",
                            "/dev/null",
                            "-S",
                            self.socket,
                            "-C",
                            "attach-session",
                            "-f",
                            "no-output,ignore-size",
                            "-t",
                            target,
                            env=self.environment,
                            stdin=asyncio.subprocess.PIPE,
                            stdout=asyncio.subprocess.PIPE,
                            stderr=asyncio.subprocess.DEVNULL,
                        )
                        if await self.response() is None:
                            raise EOFError
                    commands = [argv]
                    if ";" in argv:
                        i = argv.index(";")
                        commands = [argv[:i], argv[i + 1 :]]
                    buf = "".join(shlex.join(cmd) + "\n" for cmd in commands)
                    self.control.stdin.write(buf.encode())
                    sent = True
                    await self.control.stdin.drain()
                    results = [await self.response() for _ in commands]
                    return None if None in results else "".join(results)
            except asyncio.CancelledError:
                await self.disconnect()
                raise
            except (OSError, EOFError, TimeoutError, ValueError):
                await self.disconnect()
                # Never retry a possibly delivered input.
                if sent and argv[0] == "send-keys":
                    return None
                return await self.tm(*argv)

    async def tm(self, *argv, data=None):
        # tmux only receives a minimal environment. Input travels over stdin.
        proc = await asyncio.create_subprocess_exec(
            "/usr/bin/tmux",
            "-u",
            "-f",
            "/dev/null",
            "-S",
            self.socket,
            *argv,
            env=self.environment,
            stdin=asyncio.subprocess.PIPE
            if data is not None
            else asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            out, _ = await asyncio.wait_for(proc.communicate(data), 5)
            return out.decode("utf8", "replace") if proc.returncode == 0 else None
        finally:
            if proc.returncode is None:
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
                await proc.wait()

    async def start(self, p):
        if p.launching or p.open:
            return
        p.launching = True
        p.note = ""
        try:
            async with self.mutex:
                argv = engine.launch(p.i, p.agent)
                r = await self.tm(
                    "new-session",
                    "-d",
                    "-s",
                    p.name,
                    "-x",
                    str(COLS),
                    "-y",
                    str(ROWS),
                    *argv,
                )
                if r is None and await self.tm("has-session", "-t", p.target) is None:
                    raise OSError("Terminal did not open")
                await self.tm(
                    "set-option",
                    "-t",
                    p.name,
                    "status",
                    "off",
                    ";",
                    "resize-window",
                    "-t",
                    p.target,
                    "-x",
                    str(COLS),
                    "-y",
                    str(ROWS),
                )
                p.open = True
                p.native = p.menu = False
                p.direct_words.clear()
                p.mouse = False
                p.alternate = False
                p.offset = 0
        except (TimeoutError, OSError, ValueError):
            p.note = "Could not start · Enter retries"
        finally:
            p.launching = False

    async def read(self, p):
        if not p.open:
            return False
        off = p.offset
        result = await self.fast_tm(
            "display-message",
            "-p",
            "-t",
            p.target,
            "#{cursor_x} #{cursor_y} #{cursor_flag} #{history_size} #{alternate_on} #{mouse_any_flag} #{mouse_sgr_flag}",
            ";",
            "capture-pane",
            "-ep",
            "-t",
            p.target,
            "-S",
            str(-off),
            "-E",
            str(ROWS - 1 - off),
        )
        if result is None:
            p.open = False
            p.frame = ()
            p.note = "Terminal closed · Enter reopens"
            return True
        info, _, raw = result.partition("\n")
        try:
            x, y, visible, history, alt, mouse, sgr = map(int, info.split())
        except ValueError:
            return False
        p.menu = p.agent != 2 and is_menu(raw)
        p.alternate = bool(alt)
        p.mouse = bool(alt and mouse and sgr)
        p.history_size = 0 if alt else history
        p.offset = min(p.offset, p.history_size)
        if p.offset != off:
            return True
        frame = (x, y, visible and not off, raw.split("\n")[:ROWS])
        if p.frame == frame:
            return False
        p.frame = frame
        return True

    async def literal(self, p, char):
        if not p.open or len(char) != 1 or not 32 <= ord(char) <= 126:
            return False
        p.offset = 0
        return (
            await self.fast_tm("send-keys", "-t", p.target, "-H", f"{ord(char):02x}")
            is not None
        )

    async def send(self, p, key=None, text=None):
        if p.open and key in ("WheelUp", "WheelDown"):
            # Full-screen clients keep their own scrollback. Only deliver a
            # wheel event if the client requested SGR mouse reporting.
            if not p.mouse:
                return False
            button = 64 if key == "WheelUp" else 65
            wheel = f"\x1b[<{button};28;8M".encode()
            return (
                await self.fast_tm(
                    "send-keys", "-t", p.target, "-H", *(f"{b:02x}" for b in wheel)
                )
                is not None
            )
        if not p.open or (key is not None and key not in NAV):
            return False
        if text is not None and (
            len(text) > 8192 or any(ord(ch) < 32 or ord(ch) == 127 for ch in text)
        ):
            return False
        if text:
            # A uniquely named buffer prevents interleaved paste across projects.
            if (
                await self.tm("load-buffer", "-b", p.name, "-", data=text.encode())
                is None
            ):
                return False
            if (
                await self.tm("paste-buffer", "-p", "-d", "-b", p.name, "-t", p.target)
                is None
            ):
                return False
            # Shell input is ordered on the PTY. Agent TUIs need time to
            # recognise a bracketed paste before receiving the submit key.
            if key and p.agent != 2:
                await asyncio.sleep(0.16)
        if key and await self.fast_tm("send-keys", "-t", p.target, key) is None:
            return False
        p.offset = 0
        return True

    async def stop(self):
        await self.disconnect()
        if Path(self.socket).exists():
            await self.tm("kill-server")
        self.tmp.cleanup()
