"""Exercise Mona's real keyboard handler, terminal and LCD renderer offline."""

import asyncio
import time
from types import SimpleNamespace
from unittest.mock import patch

import engine
import morse
import view
from desk import BACK, DOWN, ENTER, KEYS, LEFT, RIGHT, TALK, UNDO, UP, Desk, tick


async def check():
    s = Desk()
    s.connected = True
    s.ready = [True, True]
    s.voice = SimpleNamespace(pending=False)
    assert engine.PROJECTS[0][1] == "Global"
    assert "--yolo" in engine.launch(0, 0)
    assert "--dangerously-skip-permissions" in engine.launch(0, 1)

    def hit(*buttons):
        for button in buttons:
            code = next(k for k, v in KEYS.items() if v == button)
            for value in (1, 1, 2, 2, 0, 0):
                s.key(code, value)
            assert not s.held
            assert s.frame().size == (480, 320)

    def hint(expected):
        with patch.object(view, "label", wraps=view.label) as draw:
            s.frame()
            assert any(call.args[3] == expected for call in draw.call_args_list)

    async def settle():
        if s.tasks:
            await asyncio.gather(*list(s.tasks))

    frames = []

    def painted():
        if s.mode == "terminal" and s.t.frame and not s.t.draft:
            frames.append(
                (time.monotonic(), "\n".join(s.t.frame[-1]), s.frame().tobytes())
            )

    s.paint = painted
    poll = asyncio.create_task(tick(s))
    try:
        command = "Undo  ·  Commands"
        delete = "Undo  ·  Delete word"
        hit(ENTER, LEFT, ENTER)
        await settle()
        p = s.t
        assert s.agent == 2 and p.open
        await asyncio.sleep(0.55)
        assert "Projects $" in str(p.frame)
        hint(command)
        s.speech("Hold TALK to speak", final="one two")
        s.speech("Hold TALK to speak", final="three four")
        hint(delete)
        hit(UNDO)
        assert p.draft == ["one two three"]
        hit(UNDO, UNDO)
        assert p.draft == ["one"] and s.mode == "terminal"
        hit(UNDO)
        assert not p.draft and s.mode == "terminal"
        hint(command)
        hit(UNDO)
        assert s.mode == "menu"
        hit(ENTER)
        assert s.mode == "type"
        hint(command)
        hit(ENTER, RIGHT, ENTER)
        assert p.draft == ["qw"]
        hint(delete)
        hit(UP, LEFT, ENTER)
        assert p.draft == ["q"]
        hit(UNDO)
        hint(command)
        assert not p.draft and s.mode == "type"
        hit(UNDO)
        assert s.mode == "menu"
        hit(BACK)
        assert s.mode == "terminal"
        s.voice.pending = True
        hit(ENTER)
        assert not p.pending
        s.voice.pending = False
        s.quick_menu()
        assert s.mode == "menu"
        s.quick_menu()
        assert s.mode == "terminal"

        async def hold(button, duration):
            key = next(k for k, v in KEYS.items() if v == button)
            s.key(key, 1)
            await asyncio.sleep(duration)
            s.key(key, 2)
            s.key(key, 0)

        await hold(BACK, 0.77)
        assert s.mode == "morse"
        await hold(LEFT, 0.08)
        await hold(LEFT, 0.38)
        assert s.morse.marks == ".-" and s.morse.letter() == "a"
        await asyncio.sleep(0.83)
        await settle()
        await asyncio.sleep(0.17)
        assert s.mode == "morse" and not p.draft and "Projects $ a" in str(p.frame)
        hit(RIGHT)
        await hold(RIGHT, 0.57)
        hit(LEFT, ENTER)
        await settle()
        await asyncio.sleep(0.26)
        assert s.morse.upper and not p.draft and "Projects $ a E" in str(p.frame)
        hit(TALK)
        await settle()
        await asyncio.sleep(0.22)
        assert "Projects $ a E" not in str(p.frame)
        talk_key = next(k for k, v in KEYS.items() if v == TALK)
        down_key = next(k for k, v in KEYS.items() if v == DOWN)
        s.key(talk_key, 1)
        await asyncio.sleep(0.62)
        assert s.morse.chart
        s.key(down_key, 1)
        s.key(down_key, 0)
        assert s.morse.numbers and s.frame().size == (480, 320)
        s.key(talk_key, 0)
        assert not s.morse.chart
        hit(UNDO)
        await settle()
        await asyncio.sleep(0.23)
        assert "Projects $ a" not in str(p.frame) and not p.direct_words
        hit(UNDO, BACK)
        assert s.mode == "morse"
        await hold(BACK, 0.77)
        assert s.mode == "terminal" and not p.draft
        hit(UNDO, DOWN, DOWN, ENTER)
        assert s.mode == "morse" and not p.draft
        hit(LEFT, BACK)
        await settle()
        await asyncio.sleep(0.25)
        assert s.mode == "terminal" and "Projects $ e" in str(p.frame)
        assert not p.draft and len(morse.DECODE) == 52
        assert await s.server.send(p, "C-u")
        p.direct_words.clear()
        print(
            "PASS: direct Morse, live terminal, no draft, chart, caps, space, backspace, undo and exit"
        )
        assert await s.server.send(p, "Enter", "seq 1 45")
        await asyncio.sleep(0.47)
        assert p.history_size > 5 and "45" in str(p.frame)
        s.terminal_refresh.clear()
        hit(UP)
        assert s.terminal_refresh.is_set()
        await asyncio.sleep(0.26)
        assert s.mode == "scroll" and p.offset == 5 and "45" not in str(p.frame)
        hit(DOWN)
        await asyncio.sleep(0.26)
        assert s.mode == "terminal" and p.offset == 0 and "45" in str(p.frame)
        hit(UP, BACK)
        assert s.mode == "terminal" and p.offset == 0
        s.terminal_refresh.clear()
        hit(LEFT)
        await settle()
        # The polling task may already have consumed the signal. Test a
        # completed key delivery in isolation as well.
        with patch.object(s.terminal_refresh, "set", wraps=s.terminal_refresh.set) as wake:
            hit(RIGHT)
            await settle()
            wake.assert_called_once()
        print("PASS: real shell scroll up and down, Back to live")
        # Check display refresh before process exit. These markers are never
        # present literally in the echoed command.
        p.insert("printf 'FRAME-%s\\n' ONE; sleep 1.4; printf 'FRAME-%s\\n' TWO")
        hit(ENTER, ENTER)
        assert p.pending
        await settle()
        assert not p.draft
        await asyncio.sleep(2.1)
        mid = [f for f in frames if "FRAME-ONE" in f[1] and "FRAME-TWO" not in f[1]]
        last = [f for f in frames if "FRAME-TWO" in f[1]]
        assert mid and last and mid[0][0] < last[0][0] and mid[0][2] != last[0][2]
        assert last[0][1].count("FRAME-TWO") == 1
        print(
            "PASS: intermediate and final rendered frames",
            round(last[0][0] - mid[0][0], 2),
            "seconds apart",
        )
        p.insert("pwd")
        hit(BACK, DOWN, ENTER)
        await settle()
        assert s.t is not p and not s.t.draft
        hit(BACK, UP, ENTER)
        assert s.t is p and p.draft == ["pwd"]
        hit(UNDO, BACK, UNDO)
        assert s.mode == "menu"
        hit(BACK, BACK, BACK)
        assert s.mode == "apps"
        hit(BACK)
        assert s.mode == "test"
        hit(BACK)
        assert s.mode == "apps"
        print(
            "PASS: held Undo, single-word deletion, empty draft menu, typing, single submit, per-project state"
        )
    finally:
        poll.cancel()
        await asyncio.gather(poll, return_exceptions=True)
        await settle()
        await s.server.stop()


if __name__ == "__main__":
    asyncio.run(check())
