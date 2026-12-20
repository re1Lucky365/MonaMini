"""Exercise the LCD controls without writing personal settings or using a live session."""

import asyncio
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import prefs
import view
from console import is_menu
from desk import BACK, DOWN, ENTER, KEYS, LEFT, RIGHT, UNDO, UP, Desk, tick


async def check(path):
    s = Desk(settings=prefs.Settings(path))
    s.connected = True
    s.voice = SimpleNamespace(pending=False)
    s.ready = [True, True]

    def tap(*keys):
        for key in keys:
            code = next(c for c, v in KEYS.items() if v == key)
            for value in (1, 2, 0):
                s.key(code, value)
            assert not s.held

    async def wait():
        if s.tasks:
            await asyncio.gather(*list(s.tasks))

    try:
        tap(ENTER, UP, ENTER)
        assert s.mode == "settings" and s.settings.level == 70
        assert s.frame().getpixel((0, 0))[0] == round(255 * 0.70)
        tap(*([LEFT] * 7))
        assert s.settings.level == 20
        tap(*([RIGHT] * 10))
        assert s.settings.level == 100
        tap(LEFT, DOWN, LEFT, BACK)
        assert s.mode == "home" and s.focus_settings
        saved = prefs.Settings(path)
        assert saved.level == 90 and not saved.indicator
        s.dial_update((14, False, 0))
        s.dial_update((15, False, 1))
        assert not s.popup_until
        tap(ENTER, DOWN, RIGHT, ENTER, DOWN)
        assert not s.focus_settings and s.i == 0 and prefs.Settings(path).indicator
        print("PASS: Settings wrap, clamps, pixel scale, save and reload")
        s.dial_update(None)
        s.dial_update((25, False, 2))

        def overlay():
            return s.frame().crop((80, 45, 400, 82)).tobytes()

        clean = overlay()
        assert not s.popup_until
        s.dial_update((25, False, 3))
        loud = overlay()
        assert loud != clean and s.popup_until > time.monotonic()
        s.dial_update((25, True, 4))
        assert overlay() not in (loud, clean)
        s.popup_until = time.monotonic() - 0.01
        poll = asyncio.create_task(tick(s))
        try:
            await asyncio.sleep(0.24)
            assert s.popup_until == 0 and overlay() == clean
        finally:
            poll.cancel()
            await asyncio.gather(poll, return_exceptions=True)
        print("PASS: silent initial dial, end stop, mute, popup expiry")
        assert is_menu("› /model    choose a model\n› /")
        assert is_menu("❯ 1. Default (recommended)")
        assert is_menu("← → switch tabs · esc to close")
        assert not is_menu("working · esc to interrupt")
        assert not is_menu("› /model\n  ordinary text\n❯ ")
        p = s.t
        p.open = True
        s.mode = "terminal"
        s.server.send = AsyncMock(return_value=True)
        tap(UNDO, DOWN, LEFT, ENTER)
        assert s.mode == "settings"
        tap(BACK)
        assert s.mode == "menu" and view.menu_items(s.agent)[s.choice][1] == "settings"
        tap(BACK)
        assert s.mode == "terminal"
        s.server.send.assert_not_awaited()
        p.menu = True
        p.mouse = True
        for mode in ("terminal", "morse"):
            s.mode = mode
            for key, expected in ((UP, "Up"), (DOWN, "Down"), (BACK, "Escape")):
                tap(key)
                await wait()
                assert s.server.send.await_args.args[1] == expected and s.mode == mode
        p.menu = False
        tap(UP)
        await wait()
        assert s.server.send.await_args.args[1] == "WheelUp"
        tap(DOWN)
        await wait()
        assert s.server.send.await_args.args[1] == "WheelDown"
        p.insert("untouched voice draft")
        tap(UNDO, BACK)
        assert s.mode == "morse" and p.draft == ["untouched voice draft"]
        tap(BACK)
        assert s.mode == "terminal" and p.draft == ["untouched voice draft"]
        print("PASS: nested menus, Escape, wheel routing and draft isolation")
    finally:
        await s.server.stop()


async def wheel():
    # A real full-screen terminal client with a raw mouse listener.
    s = Desk()
    s.agent = 2
    p = s.t
    client = r"""
import os,tty,time
tty.setraw(0)
os.write(1,b'\x1b[?1049h\x1b[?1003h\x1b[?1006hREADY')
for code in (64,65):
    packet=f'\x1b[<{code};28;8M'.encode()
    buf=b''
    while len(buf)<len(packet):
        buf+=os.read(0,len(packet)-len(buf))
    assert buf==packet
print('OK',flush=True)
time.sleep(3)
"""
    try:
        assert (
            await s.server.tm(
                "new-session",
                "-d",
                "-s",
                p.name,
                "-x",
                "60",
                "-y",
                "19",
                "/usr/bin/python3",
                "-c",
                client,
            )
            is not None
        )
        p.open = True
        await asyncio.sleep(0.2)
        await s.server.read(p)
        assert p.alternate and p.mouse
        for key in ("WheelUp", "WheelDown"):
            assert await s.server.send(p, key)
        await asyncio.sleep(0.2)
        await s.server.read(p)
        assert "READYOK" in str(p.frame)
        print("PASS: full-screen tmux application received both scroll events")
    finally:
        await s.server.stop()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(check(Path(root) / "display.json"))
    asyncio.run(wheel())
