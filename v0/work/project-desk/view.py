"""480 x 320 LCD layouts. Rendered at native resolution."""

import re
import textwrap
import time
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

import art
import clocks
import jobs
from engine import PROJECTS, TOOLS
from games import MENU as GAME_MENU
from morse import LETTERS, SYMBOLS

PAPER = "#fff7e9"
INK = "#37283c"
PLUM = "#4a304a"
DIM = "#745d69"
PINK = "#ffc6cd"
PEACH = "#ff9d71"
ROSE = "#a43652"
LINE = "#e9d9ca"
GREEN = "#19745c"
WHITE = "#ffffff"
PAL = {
    "k": "#452a40",
    "w": "#fff9e9",
    "p": "#ff97b0",
    "r": "#d74d6a",
    "o": "#ff9156",
    "y": "#ffdb80",
    "g": "#76cdab",
    "t": "#388e77",
    "b": "#b3afff",
    "v": "#8270d5",
    "h": "#885844",
    "s": "#ffc391",
}
SPRITES = [
    (
        "...kk...kk...",
        "..kwwkkkwwk..",
        ".krrrrrrrrrk.",
        ".krwwrrrwwrk.",
        ".krrrrrrrrrk.",
        ".kkkkkkkkkkk.",
        ".kwwwwwwwwwk.",
        ".kwwkwwkkwwk.",
        ".kwkkwwwkwwk.",
        ".kwwkwwkwwwk.",
        ".kwwkwwkwwwk.",
        ".kwwwwwwwwwk.",
        "..kkkkkkkkk..",
    ),
    (
        ".....kkk.....",
        "...kkyyykk...",
        ".kkyyywwyykk.",
        "kyyywwyyyyyyk",
        "kkyyyyyyyyykk",
        "kokkyyyyykkhk",
        "koooykkkyohhk",
        "koowookohhhhk",
        "koooookohhhhk",
        "kkoooohohhhkk",
        "..kkoohhhkk..",
        "....kkhkk....",
        "......k......",
    ),
    (
        "....kkkkk....",
        "...khhhhhk...",
        "..khhssshhk..",
        "..khssssshk..",
        "..khkskskhk..",
        "..khssssshk..",
        "..khhssshhk..",
        ".khhhhswhhhk.",
        ".khhhtwwthhk.",
        "khhtggttgtthk",
        "khtgggssstttk",
        "khttttttssgtk",
        "kkkkkkkkkkkkk",
    ),
    (
        "..kkkkkkkkk..",
        ".kggggggggtk.",
        ".kgkggggggtk.",
        "kkgkggggggtk.",
        ".kgkrrgrrgtk.",
        ".kgkrpprrgtk.",
        "kkgkgrrrggtk.",
        ".kgkggrgggtk.",
        ".kgkggggggtk.",
        "kkgkggggggtk.",
        ".ktttttttttk.",
        ".kwwwwwwwwwk.",
        "..kkkkkkkkkk.",
    ),
    (
        "....kkkkk....",
        "...kbbbbbk...",
        "..kbwwbbbbk..",
        ".kbwbbbbbbvk.",
        ".kbbbkkbbbvk.",
        ".kbkwbbwkbbk.",
        ".kbkkbbkkbvk.",
        ".kpbbbbbbpvk.",
        "..kvbbbbvvk..",
        "..kbbbbbbbk..",
        ".kbkbkbkbkbk.",
        "kbbkbkvkbkbbk",
        ".kk.k.k.k.kk.",
    ),
    (
        ".....kkk.....",
        "....kpppk....",
        "..kkkpppkkk..",
        ".kpwpppppppk.",
        ".kpppyyypppk.",
        "..kpyyyyypk..",
        "..kpyyyyypk..",
        ".kpppyyypppk.",
        ".kpppppppppk.",
        "..kkkpppkkk..",
        "....kpppk....",
        ".....kkk.....",
    ),
]


@lru_cache(maxsize=32)
def font(s, bold=False):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans"
        + ("-Bold" if bold else "")
        + ".ttf",
        s,
    )


def sprite(d, i, x, y, scale=2):
    for row, line in enumerate(SPRITES[i]):
        for col, c in enumerate(line):
            if c in PAL:
                l = x + col * scale
                t = y + row * scale
                d.rectangle((l, t, l + scale - 1, t + scale - 1), fill=PAL[c])


def label(d, x, y, msg, size=16, color=INK, bold=False, anchor="lm", maxw=460):
    f = font(size, bold)
    while size > 12 and f.getlength(msg) > maxw:
        size -= 1
        f = font(size, bold)
    if f.getlength(msg) > maxw:
        msg = msg[: int(len(msg) * maxw / f.getlength(msg))] + "…"
        while f.getlength(msg) > maxw:
            msg = msg[:-2] + "…"
    d.text((x, y), msg, font=f, anchor=anchor, fill=color)


def panel(d, box, r, fill, stroke=None):
    d.rounded_rectangle(box, r, fill=fill, outline=stroke, width=1)


def dot(d, x, y, col, r=4):
    d.ellipse((x - r, y - r, x + r, y + r), fill=col)


def footer(d, text, right="", emph=False):
    d.rectangle((0, 284, 479, 319), fill=PLUM if not emph else ROSE)
    edge = 461
    if right:
        label(d, 463, 301, right, 15, PINK, True, "rm", 200)
        edge -= font(15, True).getlength(right) + 14
    label(d, 16, 301, text, 15, PAPER, True, maxw=edge - 16)


KEYBOARDS = (
    "qwertyuiop" + "asdfghjkl/" + "zxcvbnm.-_" + "⌫◀▶ ,:?!@✓",
    "QWERTYUIOP" + "ASDFGHJKL/" + "ZXCVBNM.-_" + "⌫◀▶ ,:?!@✓",
    "1234567890" + "!@#$%^&*()" + "-_=+[]{}:;" + "⌫◀▶ /|~?.✓",
    "0123456789" + "<>?,./\\|`~" + "'\"()[]{}&$" + "⌫◀▶ =-+#%✓",
)
assert all(len(x) == 40 for x in KEYBOARDS)


def undo_hint(t):
    return "Undo  ·  Delete word" if t.draft else "Undo  ·  Commands"


def menu_items(a):
    commands = (
        ("Morse", "morse"),
        ("/model", "/model"),
        ("/resume", "/resume"),
        ("/new", "/new") if a == 0 else ("/clear", "/clear"),
    )
    if a == 2:
        commands = (
            ("Morse", "morse"),
            ("Erase line", "C-u"),
            ("Home", "Home"),
            ("End", "End"),
        )
    return (
        ("Type", "type"),
        ("/ list", "/") if a != 2 else ("Ctrl D", "C-d"),
        ("Escape", "Escape"),
        ("Ctrl C", "C-c"),
        ("Tab", "Tab"),
        ("Shift Tab", "BTab"),
        ("⌫", "BSpace"),
        ("Settings", "settings"),
        *commands,
        ("Paste", "paste"),
        ("Clear draft", "clear"),
        ("Arrow keys", "native"),
        ("Shell" if a != 2 else "Agent", "switch"),
    )


def home(d, s):
    sprite(d, 5, 13, 9)
    label(d, 49, 22, "Mona", 22, INK, True)
    label(d, 132, 23, "/   Projects", 16, DIM)
    label(d, 462, 22, time.strftime("%H:%M"), 16, PLUM, True, "rm")
    for i, (_, name) in enumerate([*PROJECTS, ("", "Settings")]):
        y = 39 + 29 * i
        pref = i == len(PROJECTS)
        selected = s.focus_settings if pref else not s.focus_settings and i == s.i
        if selected:
            panel(d, (10, y, 469, y + 27), 9, PINK)
        if pref:
            for dy, dx in [(7, 31), (14, 40), (21, 34)]:
                d.line((26, y + dy, 46, y + dy), PLUM, 2)
                dot(d, dx, y + dy, PLUM, 3)
            label(d, 421, y + 14, f"{s.settings.level}%", 13, DIM, False, "rm")
        elif i == 0:
            label(d, 36, y + 15, "~", 24, PLUM, True, "mm")
        else:
            sprite(d, i - 1, 23, y + 1)
        label(d, 62, y + 15, name, 17, PLUM, selected, maxw=274)
        live = [t for (j, _), t in s.threads.items() if j == i and t.open]
        if live:
            for j, t in enumerate(live):
                dot(d, 410 - 11 * j, y + 15, GREEN)
        elif i == 0:
            label(d, 421, y + 15, "All projects", 13, DIM, False, "rm")
        if selected:
            d.line([(443, y + 10), (449, y + 15), (443, y + 20)], fill=PLUM, width=3)
    label(d, 16, 260, "← →", 18, PLUM, True)
    for a, name in enumerate(TOOLS):
        x = 67 + 134 * a
        on = s.agent == a
        panel(
            d, (x, 243, x + 125, 276), 14, PLUM if on else PAPER, None if on else LINE
        )
        ready = a == 2 or s.ready[a]
        dot(d, x + 19, 259, ("#8ce0bc" if on else GREEN) if ready else PEACH)
        label(d, x + 33, 259, name, 16, PAPER if on else PLUM, on)
    if s.connected and s.focus_settings:
        footer(d, "↑ ↓  Select", "↵  Settings")
    elif s.connected:
        footer(d, "↑ ↓  Project    ↵  Open", "Undo  ·  Commands")
    else:
        footer(d, "Connect your Pico keypad", emph=True)


@lru_cache(maxsize=8)
def mono(size, bold=False):
    return ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono"
        + ("-Bold" if bold else "")
        + ".ttf",
        size,
    )


ANSI = re.compile(r"\x1b\[([0-9;:]*)m")
COLORS = (INK, "#a8264a", "#14654b", "#905110", "#30529e", "#843990", "#176476", DIM)


def colour(n):
    if n < 16:
        return COLORS[n % 8]
    if n >= 232:
        return DIM
    return rgb(*[(n - 16) // q % 6 * 42 for q in (36, 6, 1)])


def rgb(r, g, b):
    brightest = max(r, g, b)
    if max(r, g, b) - min(r, g, b) < 24:
        return INK if brightest < 170 else DIM
    factor = 136 / max(1, brightest)
    return tuple(int(14 + max(0, n) * factor) for n in (r, g, b))


@lru_cache(maxsize=100)
def strip_row(line, fg, bold, reverse, bg):
    # Preserve emphasis and selection without using a dark terminal palette.
    im = Image.new("RGB", (480, 14), "#fffcf5")
    d = ImageDraw.Draw(im)
    x = 5
    tokens = ANSI.split(line)
    for i, part in enumerate(tokens):
        if i % 2 == 0:
            if not part:
                continue
            text = part.expandtabs(4).replace("\x1b", "")
            width = mono(13).getlength(text)
            if reverse or bg:
                d.rectangle((x, 0, x + width, 13), fill=PINK if reverse else "#f6e2dd")
            d.text(
                (x, 11),
                text,
                fill=PLUM if reverse else fg,
                font=mono(13, bold),
                anchor="ls",
            )
            x += width
            continue
        codes = [int(n) if n and len(n) < 5 else 0 for n in re.split("[;:]", part)]
        while codes:
            k = codes.pop(0)
            if k == 0:
                fg, bold, reverse, bg = INK, False, False, False
            elif k in (1, 22):
                bold = k == 1
            elif k in (7, 27):
                reverse = k == 7
            elif k == 39:
                fg = INK
            elif k == 49:
                bg = False
            elif 30 <= k <= 37 or 90 <= k <= 97:
                fg = COLORS[k % 10]
            elif 40 <= k <= 47 or 100 <= k <= 107:
                bg = True
            elif k in (38, 48) and codes:
                kind = codes.pop(0)
                if kind == 5 and codes:
                    c = colour(codes.pop(0))
                elif kind == 2 and len(codes) >= 3:
                    c = rgb(*codes[:3])
                    codes = codes[3:]
                else:
                    continue
                if k == 38:
                    fg = c
                else:
                    bg = True
    return im, (fg, bold, reverse, bg)


def top(d, s):
    d.rectangle((0, 0, 479, 26), fill="#f5e7dc")
    dot(d, 14, 13, GREEN if s.t.open else PEACH)
    label(d, 26, 13, PROJECTS[s.i][1], 14, PLUM, True, maxw=290)
    label(
        d,
        468,
        13,
        TOOLS[s.agent] + "   /   " + ("global" if not s.i else "local"),
        13,
        ROSE,
        True,
        "rm",
        151,
    )


def terminal(im, d, s):
    t = s.t
    x, y, visible, rows = t.frame or (0, 0, False, [])
    style = (INK, False, False, False)
    for row, line in enumerate(rows):
        strip, style = strip_row(line, *style)
        im.paste(strip, (0, 27 + row * 14))
    if visible and 0 <= x < 60 and 0 <= y < 19:
        start = 5 + round(x * mono(13).getlength("0"))
        d.rectangle((start, 39 + y * 14, start + 6, 40 + y * 14), fill=ROSE)
    if not t.frame:
        label(
            d,
            240,
            143,
            t.note or "Opening " + TOOLS[s.agent] + "…",
            18,
            PLUM,
            True,
            "mm",
        )
    tip = "↑↓ Scroll   Hold Back for Morse"
    if t.selecting:
        tip = "↑↓ Select    ↵ Choose    Back Esc"
    if t.note:
        tip = t.note
    if s.mode == "scroll":
        tip = "↑ ↓  History    Back  Return to live view"
    if t.pending:
        tip = "Sending…"
    if not s.connected:
        tip = "Reconnect the Pico keypad"
    d.rectangle((0, 294, 479, 319), fill=PLUM)
    if s.mode == "morse" and s.connected:
        m = s.morse
        status = "Morse  " + ("ABC" if m.upper else "abc")
        if m.marks:
            status = (
                "Morse   "
                + m.marks.replace(".", "•").replace("-", "−")
                + "   "
                + (m.letter() or ("?" if m.invalid else "…"))
            )
        label(d, 10, 306, status, 15, PINK, True, "lm", 174)
        hint = (
            "↑↓ Select    ↵ Choose    Back Esc"
            if t.selecting
            else "↑↓ Scroll    ↵ Run    Hold TALK for chart"
        )
        if m.marks:
            hint = (
                "Undo  ·  Erase mark"
                if m.invalid
                else "↵ Letter    → Space    Undo Erase"
            )
        label(d, 469, 306, t.note or hint, 14, PAPER, True, "rm", 282)
    elif s.mode == "terminal" and s.connected and not t.pending:
        label(d, 12, 306, tip, 14, PAPER, True, "lm", 280)
        label(d, 468, 306, undo_hint(t), 14, PINK, True, "rm", 174)
    else:
        label(d, 240, 306, tip, 14, PAPER, True, "mm", 466)


def compose(d, t, s, typing=False):
    status = "Type" if typing else s.status if s.listening else "Draft"
    label(d, 15, 43, status, 15, ROSE, True)
    label(
        d,
        462,
        43,
        t.note or ("abc  ABC  123  #+=" if typing else "Local until sent"),
        13,
        DIM,
        False,
        "rm",
        302,
    )
    text = "".join(t.draft)
    pos = t.cursor
    if s.listening:
        text = text + (" " if text else "") + (s.live or "…")
        pos = len(text)
    cols = 46
    n = 3 if typing else 8
    top = max(0, pos // cols - n + 1)
    for idx in range(n):
        start = (top + idx) * cols
        y = 59 + 22 * idx
        d.text((16, y), text[start : start + cols], fill=INK, font=mono(16))
        if start <= pos < start + cols:
            x = 16 + round(mono(16).getlength("0") * (pos - start))
            d.rectangle((x, y + 2, x + 1, y + 19), fill=ROSE)
    if typing:
        for j, ch in enumerate(KEYBOARDS[s.page]):
            x = 6 + j % 10 * 47
            y = 130 + j // 10 * 38
            on = s.pos == j
            panel(
                d,
                (x, y, x + 43, y + 33),
                7,
                PLUM if on else PINK if ch in "⌫✓" else "#f5e7df",
            )
            label(
                d,
                x + 21,
                y + 16,
                "␣" if ch == " " else ch,
                19,
                PAPER if on else INK,
                False,
                "mm",
            )
        footer(d, "↵ Type   TALK Page   Back Done", undo_hint(t))
    elif s.listening:
        footer(d, "Release to finish", "Undo  ·  Cancel", True)
    else:
        label(d, 16, 259, "← Commands    → Type    Back  ·  Projects", 15, DIM)
        footer(d, "TALK  Add words    ↵  Send", undo_hint(t))


def mic_panel(d, s):
    clip = s.replay
    busy = s.listening
    sprite(d, 5, 15, 9)
    label(d, 51, 22, "Mic & keys", 21, PLUM, True)
    status = s.status if busy else clip.error or s.status
    if clip.playing:
        status = "Playing last clip"
    if not s.connected:
        status = "Waiting for Pico"
    label(d, 462, 22, status, 15, ROSE if busy else DIM, True, "rm", 255)
    d.line((15, 42, 465, 42), LINE, 2)

    text = " ".join((*s.history, s.live)).strip()
    if text:
        lines = []
        line = ""
        for word in text.split():
            candidate = (line + " " + word).strip()
            if line and font(18).getlength(candidate) > 440:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
        s.offset = min(max(s.offset, 0), max(0, len(lines) - 5))
        end = len(lines) - s.offset
        for i, line in enumerate(lines[max(0, end - 5):end]):
            label(d, 18, 58 + i * 21, line, 18, maxw=440)
        if len(lines) > 5:
            y = 49 + round(73 * (end - 5) / (len(lines) - 5))
            panel(d, (465, y, 468, y + 25), 1, ROSE)
    else:
        label(d, 240, 88, "Hold TALK and say a few words.", 19, INK, True, "mm")
        label(d, 240, 117, "Release to see the transcript.", 17, DIM, anchor="mm")

    if clip.pcm:
        elapsed = time.monotonic() - clip.started if clip.started else 0
        panel(d, (14, 160, 465, 201), 11, PLUM)
        action = "↵  Stop" if clip.playing else "↵  Replay"
        label(d, 26, 181, action, 16, PAPER, True)
        scale = max(1, max(clip.bars))
        for i, peak in enumerate(clip.bars):
            amp = 1 + round(12 * (peak / scale)**0.5)
            x = 131 + 4 * i
            col = PEACH if i < elapsed / clip.seconds * len(clip.bars) else PINK
            d.line((x, 181 - amp, x, 181 + amp), col, 2)
        label(d, 351, 181, f"{clip.seconds:.1f}s", 14, PAPER, True, "rm")
        label(d, 452, 181, "←  Clear", 15, PINK, True, "rm")
    else:
        panel(d, (14, 160, 465, 201), 11, LINE)
        tip = "Undo  ·  Cancel" if busy else "↵  Replay the last recording"
        label(d, 240, 181, tip, 16, DIM, True, "mm")

    label(d, 16, 218, f"Key test   {len(s.seen)} / 8", 15, PLUM, True)
    label(d, 463, 218, "↑ ↓  Scroll     Back  ·  Apps", 14, DIM, anchor="rm")
    for i, name in enumerate(("Back", "↑", "Undo", "Talk", "←", "↓", "→", "↵")):
        x, y = 14 + (i % 4) * 114, 234 + (i // 4) * 41
        bg, fg = ("#d5eddd", GREEN) if i in s.seen else (PAPER, DIM)
        if i in s.held:
            bg, fg = ROSE, WHITE
        panel(d, (x, y, x + 108, y + 34), 8, bg, ROSE if i == s.last else LINE)
        label(d, x + 54, y + 17, name, 20 if len(name) == 1 else 16, fg, True, "mm")


def render(s):
    if s.mode == "locked":
        return locked_panel(s)
    im = Image.new("RGB", (480, 320), PAPER)
    d = ImageDraw.Draw(im)
    if s.assistant and s.assistant.active:
        assistant_panel(d, s.assistant)
    elif s.idle:
        return clocks.idle(s.idle_track())
    elif s.song is not None:
        song_panel(im,d,s)
    elif s.mode == "test":
        mic_panel(d, s)
    elif s.mode == "apps":
        launcher(im, d, s)
    elif s.mode == "games":
        game_picker(im, d, s)
    elif s.mode == "dash":
        daisy_dash(d, s.round)
    elif s.mode == "pairs":
        pairs(d, s.round)
    elif s.mode == "spotify":
        player_panel(im, d, s.music)
    elif s.mode == "posthog":
        dashboard_panel(im, d, s.dashboard)
    elif s.mode == "jobs":
        jobs_panel(im, d, s.jobs)
    elif s.mode == "home":
        home(d, s)
    elif s.mode == "settings":
        settings_panel(d, s)
    else:
        top(d, s)
        if s.mode == "morse":
            if s.morse.chart:
                morse_panel(d, s)
            else:
                terminal(im, d, s)
        elif s.mode == "menu":
            label(d, 14, 53, "Commands", 20, PLUM, True)
            label(d, 465, 54, "Undo on an empty draft", 14, DIM, False, "rm")
            for j, (name, _) in enumerate(menu_items(s.agent)):
                x = 10 + j % 4 * 116
                y = 78 + j // 4 * 50
                on = s.choice == j
                panel(d, (x, y, x + 109, y + 43), 9, PLUM if on else "#f4e2db")
                label(d, x + 54, y + 21, name, 16, PAPER if on else INK, on, "mm", 102)
            footer(d, "Arrows  ·  Move    ↵  Select", "Back  ·  Esc")
        elif s.mode == "type" or s.t.draft or s.listening:
            compose(d, s.t, s, s.mode == "type")
        else:
            terminal(im, d, s)
    return im


def morse_panel(d, s):
    m = s.morse
    label(d, 14, 45, "Morse chart", 18, ROSE, True)
    label(d, 465, 45, "←   tap  •    hold  ━        →   space", 15, PLUM, True, "rm")
    panel(d, (12, 64, 467, 111), 9, "#f3e5dd")
    label(
        d, 24, 87, "Hold → for caps    ·    Tap TALK to erase", 14, PLUM, True, maxw=266
    )
    marks = m.marks
    if marks:
        code = marks.replace(".", "•").replace("-", "−")
        label(d, 402, 87, code, 19, PLUM, True, "rm", 98)
        panel(d, (417, 70, 460, 105), 7, PINK)
        label(
            d, 438, 87, m.letter() or ("?" if m.invalid else "…"), 21, ROSE, True, "mm"
        )
    else:
        label(d, 452, 87, "Ready", 14, GREEN, True, "rm")
    chart = SYMBOLS if m.numbers else LETTERS
    for j, (ch, code) in enumerate(chart.items()):
        x = 10 + (j // 7) * 116
        y = 126 + (j % 7) * 18
        match = code == marks
        if match:
            panel(d, (x, y - 8, x + 107, y + 8), 5, PINK)
        label(d, x + 6, y, ch.upper() if m.upper else ch, 15, PLUM, True)
        colour = ROSE if match else INK if code.startswith(marks) else "#ad9b9c"
        d.text(
            (x + 29, y - 1),
            code.replace(".", "•").replace("-", "−"),
            font=mono(16, True),
            fill=colour,
            anchor="lm",
        )
    label(d, 15, 265, "↑ ↓  Switch letters and symbols", 15, DIM)
    footer(d, "Release TALK to type", "↵  Finish letter")


def meter(d, x, y, value, *, show_level=False):
    level, muted, _ = value
    col = ROSE if muted else PLUM
    d.polygon(
        [
            (x, y - 4),
            (x + 5, y - 4),
            (x + 12, y - 10),
            (x + 12, y + 10),
            (x + 5, y + 4),
            (x, y + 4),
        ],
        fill=col,
    )
    if muted:
        d.line((x + 16, y - 4, x + 24, y + 4), col, 2)
        d.line((x + 16, y + 4, x + 24, y - 4), col, 2)
    else:
        for radius in (7, 11):
            d.arc(
                (x + 13 - radius, y - radius, x + 13 + radius, y + radius),
                -49,
                49,
                fill=col,
                width=2,
            )
    for i in range(25):
        px = x + 35 + 7 * i
        height = 9 if i % 5 == 4 else 7
        panel(
            d,
            (px, y - height, px + 4, y + height),
            2,
            (PINK if muted else ROSE) if i < level else LINE,
        )
    label(
        d,
        x + 285,
        y,
        "Muted" if muted and not show_level else f"{level} / 25",
        15,
        col,
        True,
        "rm",
    )


def volume_popup(im, value):
    d = ImageDraw.Draw(im)
    panel(d, (80, 32, 399, 80), 14, PLUM)
    panel(d, (80, 30, 399, 77), 14, PAPER, PLUM)
    meter(d, 98, 54, value)


def settings_panel(d, s):
    cfg = s.settings
    sprite(d, 5, 13, 10)
    label(d, 50, 23, "Settings", 21, PLUM, True)
    if s.volume:
        reading = "Muted" if s.volume[1] else f"Volume  {s.volume[0]} / 25"
        label(d, 252, 23, reading, 15, DIM, True, "mm")
    label(
        d,
        458,
        23,
        "Couldn’t save" if cfg.error else "Auto-save",
        14,
        ROSE if cfg.error else DIM,
        False,
        "rm",
    )
    panel(d, (12, 45, 467, 100), 11, PINK if cfg.index == 0 else PAPER, LINE)
    label(d, 30, 63, "Brightness", 17, PLUM, True)
    label(d, 445, 63, f"{cfg.level}%", 17, PLUM, True, "rm")
    panel(d, (34, 80, 443, 87), 4, WHITE if cfg.index == 0 else LINE)
    end = 34 + round(409 * cfg.level / 100)
    panel(d, (34, 80, end, 87), 4, ROSE)
    dot(d, end, 83, ROSE, 7)
    dot(d, end, 83, PAPER, 3)
    for i, y, name, enabled in (
        (1, 125, "Volume pop-up", cfg.indicator),
        (3, 169, "Wake word  ·  Hey Mona", cfg.wake),
        (4, 213, "Home screen", cfg.carousel),
        (2, 257, "Lock now", None),
    ):
        panel(d, (12, y-20, 467, y+20), 11, PINK if cfg.index == i else PAPER, LINE)
        label(d, 30, y, name, 17, PLUM, True)
        if i == 4:
            label(d, 446, y, "Carousel" if enabled else "Meadow", 17, ROSE, True, "rm")
        elif enabled is None:
            padlock(d, 416, y, 1)
        else:
            panel(d, (384, y-14, 449, y+14), 14, GREEN if enabled else DIM)
            label(d, 416, y, "On" if enabled else "Off", 15, WHITE, True, "mm")
    footer(
        d,
        "↑ ↓  Select     " + ("↵  Lock" if cfg.index == 2 else "← →  Adjust"),
        "Back  ·  Done",
    )


def padlock(d, x, y, u):
    d.rounded_rectangle(
        (x - 6 * u, y - 11 * u, x + 6 * u, y + 4 * u),
        radius=6 * u,
        outline=PLUM,
        width=3 * u,
    )
    panel(d, (x - 9 * u, y - 3 * u, x + 9 * u, y + 10 * u), 3 * u, PLUM)
    dot(d, x, y + 2 * u, PEACH, 2 * u)
    d.line((x, y + 3 * u, x, y + 6 * u), PEACH, 2 * u)


def locked_panel(s):
    # Use a fresh clock face. Never pass the player, a draft or an unlocked frame.
    im = clocks.idle()
    d = ImageDraw.Draw(im)
    status = "Locked"
    voice = s.assistant
    if voice and voice.restricted is True and s.settings.wake:
        # Only fixed labels are safe here, even during a spoken reply.
        if voice.active:
            if voice.stage == "Speaking":
                status += "  ·  Speaking"
            elif voice.stage.startswith("Listening"):
                status += "  ·  Listening"
            else:
                status += "  ·  Thinking"
        elif voice.indicator == "Hey Mona":
            status += "  ·  Hey Mona"

    half = round(font(16, True).getlength(status) / 2) + 30
    panel(d, (240 - half, 25, 240 + half, 65), 20, PAPER, PLUM)
    padlock(d, 264 - half, 45, 1)
    label(d, 254, 45, status, 16, PLUM, True, "mm")
    panel(d, (78, 246, 402, 290), 22, PAPER, PLUM)
    if s.settings.error:
        label(d, 240, 268, "Couldn’t save  ·  Try again", 16, ROSE, True, "mm")
    elif s.connected and s.volume:
        meter(d, 98, 268, s.volume, show_level=True)
    else:
        label(d, 240, 268, "Waiting for Pico", 16, DIM, True, "mm")
    return im


def stamp(im, idx, x, y, scale):
    icon = art.icon(idx, scale)
    im.paste(icon, (x - icon.width // 2, y - icon.height // 2), icon)


def choice(im, d, x, name, idx, selected):
    if selected:
        d.rounded_rectangle((x - 70, 56, x + 70, 218), 20, PLUM)
        d.rounded_rectangle((x - 70, 52, x + 70, 214), 20, PAPER, PLUM, 3)
    stamp(im, idx, x, 116, 4)
    if selected:
        panel(d, (x - 61, 173, x + 61, 206), 11, PLUM)
    label(d, x, 189, name, 21, PAPER if selected else INK, True, "mm", 116)


def assistant_panel(d, a):
    sprite(d, 5, 15, 11)
    label(d, 51, 24, "Mona", 22, PLUM, True)
    label(d, 462, 24, a.stage, 17, ROSE, True, "rm")
    d.line((15, 46, 465, 46), LINE, 2)
    if not a.answer:
        for i, size in enumerate((4, 9, 16, 8, 21, 13, 6, 16, 10, 5, 12, 6, 3)):
            x = 168 + i * 12
            panel(d, (x, 97 - size, x + 6, 97 + size), 3, ROSE if i % 2 else PEACH)
    else:
        label(d, 20, 66, a.words, 16, DIM, maxw=435)

    text = a.answer or a.words or "What would you like to know?"
    y, height, size, rows = (98, 27, 19, 7) if a.answer else (149, 28, 20, 5)
    lines = [""]
    for word in text.split():
        candidate = (lines[-1] + " " + word).strip()
        if lines[-1] and font(size).getlength(candidate) > 435:
            lines.append(word)
        else:
            lines[-1] = candidate
    if not a.answer:
        a.offset = max(0, len(lines) - rows)
    a.offset = min(a.offset, max(0, len(lines) - rows))
    for i, line in enumerate(lines[a.offset:a.offset + rows]):
        label(d, 20, y + height*i, line, size, INK, maxw=435)
    more = a.answer and len(lines) > rows
    footer(d, "↑ ↓  Scroll" if more else "Hey Mona  ·  Codex", "Back  ·  Stop")


def launcher(im, d, s):
    ready = s.assistant and s.assistant.indicator == "Hey Mona" and s.settings.wake
    clock = time.strftime("%H:%M")
    if not s.settings.carousel:
        im.paste(meadow_dock(), (0, 0))
        label(d, 240, 73, clock, 70, PLUM, True, "mm")
        panel(d, (21, 158, 459, 241), 31, PAPER, PLUM)
        for i, icon in enumerate(APP_ICONS):
            x = 65 + i * 70
            if s.app == i:
                panel(d, (x-33, 165, x+33, 234), 23, "#ffc5cc")
            stamp(im, icon, x, 200, 4 if i >= 3 else 2)
        panel(d, (165, 250, 315, 286), 18, PLUM)
        label(d, 240, 267, APP_NAMES[s.app], 18, PAPER, True, "mm")
        status = s.assistant.indicator if s.assistant and s.settings.wake else ""
        label(d, 240, 124, (status or "Mona") if s.connected else "Reconnect Pico", 16, PLUM, True, "mm")
        if ready:
            dot(d, 178, 124, GREEN)
    else:
        sprite(d, 5, 21, 17)
        label(d, 58, 29, "Mona", 23, PLUM, True)
        if ready:
            dot(d, 139, 30, GREEN)
        label(d, 453, 30, clock, 20, PLUM, True, "rm")
        for index in (-1, 0, 1):
            i = (s.app + index) % len(APP_NAMES)
            stamp(im, APP_ICONS[i], 240 + index * 162, 147, (5 if index == 0 else 2) * (2 if i >= 3 else 1))
        label(d, 240, 240, APP_NAMES[s.app] if s.connected else "Reconnect Pico", 28, PLUM, True, "mm")
        for i in range(len(APP_NAMES)):
            dot(d, 195 + i * 18, 288, ROSE if s.app == i else "#dfcfc7")


APP_NAMES = ("Projects", "Spotify", "Games", "PostHog", "Settings", "Automations")
APP_ICONS = (0, 1, 2, 3, 4, 7)


def jobs_panel(im, d, page):
    rows = page.rows
    stamp(im, 7, 30, 24, 2)
    label(d, 54, 25, "Automations", 22, PLUM, True)
    panel(d, (323, 8, 463, 41), 15, PLUM)
    label(d, 393, 24, f"‹   {jobs.FILTERS[page.group]}   ›", 16, PAPER, True, "mm")
    if not rows:
        label(d, 240, 146, "Checking schedules…" if page.busy else "No schedules here", 19, DIM, True, "mm")
    elif page.detail:
        job = rows[page.index]
        label(d, 18, 67, job.name, 22, PLUM, True, maxw=440)
        label(d, 18, 97, f"{job.host}   ·   {job.schedule}", 16, DIM, maxw=325)
        label(d, 461, 97, job.state, 16, PLUM, True, "rm")
        d.line((18, 117, 462, 117), LINE, 2)
        lines = [v for t in job.lines for v in textwrap.wrap(t, 42)]
        page.offset = min(page.offset, max(0, len(lines)-6))
        for i, line in enumerate(lines[page.offset:page.offset+6]):
            label(d, 19, 135+25*i, line, 16, INK, maxw=433)
        if page.offset + 6 < len(lines):
            label(d, 465, 260, "↓", 16, ROSE, True, "rm")
        footer(d, "↑ ↓  Scroll     ↵  Refresh", "Back  ·  List")
        return
    else:
        start = min(max(0, page.index - 1), max(0, len(rows)-4))
        for i, job in enumerate(rows[start:start+4]):
            y = 79 + i*56
            selected = i+start == page.index
            if selected:
                panel(d, (12, y-26, 460, y+26), 13, "#ffd4d8")
            colour = {"Active": GREEN, "Running": "#8163af", "Review": "#c77621", "Failed": ROSE}.get(job.state, "#b1a0a7")
            dot(d, 29, y-8, colour, 5)
            label(d, 44, y-9, job.name, 17, PLUM, True, maxw=320)
            label(d, 44, y+11, f"{job.host}   ·   {job.schedule}", 14, DIM, maxw=385)
            label(d, 446, y-8, job.state, 14, PLUM if selected else DIM, selected, "rm", 76)
        if len(rows)>4:
            y = 55 + round(178*start/(len(rows)-4))
            panel(d, (467, y, 471, y+38), 2, ROSE)
    footer(d, "↑ ↓  Select    ← →  Filter    ↵  Details", f"{page.index+1 if rows else 0} / {len(rows)}")


@lru_cache(maxsize=1)
def meadow_dock():
    return art.meadow().resize((480, 320), Image.Resampling.NEAREST)


def speaker(d, x, y, muted):
    d.rectangle((x, y - 3, x + 4, y + 3), PLUM)
    d.polygon([(x + 4, y - 3), (x + 10, y - 8), (x + 10, y + 8), (x + 4, y + 3)], PLUM)
    if muted:
        for dy in (-4, 4):
            d.line((x + 14, y + dy, x + 21, y - dy), ROSE, 2)
    else:
        for r in (6, 10):
            d.arc((x + 10 - r, y - r, x + 10 + r, y + r), -43, 43, PLUM, 2)


def game_picker(im, d, s):
    im.paste(art.meadow(), (0, 44))
    stamp(im, 2, 30, 21, 1)
    label(d, 56, 22, "Games", 22, INK, True)
    d.line((0, 43, 479, 43), PLUM, 2)
    for i, (title, _) in enumerate(GAME_MENU):
        x = 137 + 206 * i
        choice(im, d, x, title, 5 + i, s.game == i)
    panel(d, (68, 234, 412, 270), 14, PAPER)
    hint = GAME_MENU[s.game][1]
    label(d, 240, 252, hint, 17, INK, True, "mm")
    footer(d, "← →  Choose     ↵  Play", "Back  ·  Apps")


def daisy_dash(d, game):
    label(d, 23, 25, GAME_MENU[0][0], 22, PLUM, True)
    label(d, 456, 25, f"Score   {game.score}", 19, PLUM, True, "rm")
    d.rectangle((21, 46, 458, 267), PLUM)
    d.rectangle((24, 49, 455, 264), "#e0efca")
    for j in range(game.height):
        for i in range(j % 2, game.width, 2):
            x, y = 24 + i * 18, 49 + j * 18
            d.rectangle((x, y, x + 17, y + 17), "#d3e8bd")
    if game.flower:
        i, j = game.flower
        sprite(d, 5, 27 + i * 18, 52 + j * 18, 1)
    for n, (i, j) in reversed(list(enumerate(game.body))):
        x, y = 33 + i * 18, 58 + j * 18
        dot(d, x, y, PLUM, 9)
        dot(d, x, y, "#a4eb75" if n % 2 == 0 else "#67c97d", 7)
        if not n:
            dx, dy = game.heading
            for delta in (-4, 4):
                dot(d, x + dx * 3 + dy * delta, y + dy * 3 + dx * delta, INK, 2)
    if game.state != "Playing":
        panel(d, (143, 82, 337, 129), 14, PAPER, PLUM)
        label(d, 240, 105, game.state, 21, PLUM, True, "mm")
    verb = {"Ready": "Start", "Playing": "Pause", "Paused": "Resume"}.get(game.state, "Replay")
    footer(d, f"Arrows  ·  Steer    ↵  {verb}", "Back  ·  Games")


def pairs(d, game):
    label(d, 22, 24, GAME_MENU[1][0], 22, PLUM, True)
    label(d, 459, 24, f"{len(game.found) // 2} / 6 pairs     {game.moves} moves", 17, PLUM, True, "rm")
    for i, face in enumerate(game.deck):
        x, y = 23 + i % 4 * 110, 47 + i // 4 * 77
        visible = i in game.found or i in game.flipped
        bg = "#cdeecd" if i in game.found else WHITE if visible else "#d6c6fa"
        selected = game.pos == i
        d.rounded_rectangle((x, y, x + 102, y + 67), 12, bg,
                            ROSE if selected else PLUM, 4 if selected else 1)
        if visible:
            sprite(d, face, x + 32, y + 15, 3)
        else:
            label(d, x + 51, y + 33, "?", 29, PLUM, True, "mm")
    if game.won:
        panel(d, (91, 129, 389, 187), 14, PLUM)
        label(d, 240, 157, f"All paired in {game.moves} moves!", 20, PAPER, True, "mm", 275)
    footer(d, "↵  Play again" if game.won else "Arrows  ·  Move     ↵  Flip", "Back  ·  Games")


def song_panel(im,d,s):
    stamp(im,1,45,34,2)
    label(d,86,33,"Song request",24,PLUM,True)
    label(d,455,33,"Spotify",16,ROSE,True,"rm")
    panel(d,(18,68,461,216),21,PINK)
    label(d,38,92,s.song_status or "Song or artist",16,ROSE,True,maxw=392)
    lines=textwrap.wrap(s.song or "Say a song and artist",width=30)
    for i,line in enumerate(lines[-3:]):
        label(d,38,126+32*i,line,23,PLUM,True,maxw=400)
    label(d,240,250,"Mic  ·  Try again       Undo  ·  Last word",17,PLUM,True,"mm")
    footer(d,"Back  ·  Cancel","↵  Find songs" if s.song and not s.song_input else "")


def local_player(im,d,track):
    stamp(im,1,45,32,2)
    label(d,86,31,"Spotify",23,PLUM,True)
    label(d,456,31,"Now playing" if track.playing else "Paused" if track.title else "On Mona",16,ROSE,True,"rm")
    panel(d,(17,64,462,196),22,"#f7e6dc")
    for r,col in [(46,PLUM),(38,"#67445c"),(35,PLUM),(28,"#67445c"),(25,PLUM),(17,PINK),(5,PAPER)]:
        dot(d,82,128,col,r)
    label(d,148,99,track.title or "Pick a song",23,PLUM,True,maxw=294)
    label(d,148,132,track.artist or ("Spotify" if track.title else "Hold Mic and say the title"),17,ROSE,False,maxw=294)
    if track.duration:
        end=148+round(286*min(1,track.position/track.duration))
        panel(d,(148,161,434,167),3,PAPER)
        panel(d,(148,161,max(154,end),167),3,ROSE)
        dot(d,end,164,ROSE,5)
    else:
        label(d,148,166,"↑  Browse     ↓  AirPlay",15,PLUM,True)
    if track.title:
        label(d,30,239,"← Prev",17,PLUM,True)
        label(d,449,239,"Next →",17,PLUM,True,"rm")
    panel(d,(155,216,325,263),23,PLUM)
    action=("Pause" if track.playing else "Play") if track.title else "Browse"
    label(d,240,239,"↵  "+action,19,PAPER,True,"mm")
    footer(d,"↑ Browse    ·    Hold Mic to search","Back · Apps")


def player_panel(im, d, music):
    track = music.track
    if music.web and not music.error and not (music.process and music.process.browsing):
        local_player(im,d,track)
        return
    d.rectangle((0, 0, 479, 283), "#192d2b")
    mint = "#71efad"
    label(d, 22, 26, "Spotify", 22, mint, True)
    if music.web and music.process and music.process.browsing:
        web = music.process
        if web.query or web.wait_results:
            label(d,240,111,"Finding songs…",24,PAPER,True,"mm")
            label(d,240,164,web.query or "Waiting for Spotify",21,mint,True,"mm",430)
            footer(d,"Back  ·  Cancel")
            return
        if web.large and web.frame and not web.fault:
            im.paste(web.frame,(0,0))
            return
        d.rectangle((0, 0, 479, 283), "#171719")
        if web.frame and not web.fault:
            im.paste(web.frame, ((480 - web.frame.width)//2, 0))
        else:
            label(d, 240, 142, "Opening player…", 20, PAPER, True, "mm")
        footer(d, "↵ Click   Undo · List", "Back · Player")
        return
    label(d, 457, 26, "AirPlay" if music.airplay else "Web player" if music.web else "Connect", 17, PAPER, True, "rm")
    if not track.title or music.error:
        stamp(im, 1, 240, 97, 3)
        if music.error:
            title, hint = music.error, "↵  Retry or use ↓ to switch receivers"
        elif music.airplay:
            title = "Play Spotify on your iPhone"
            hint = "Control Centre  →  AirPlay  →  Mona"
            panel(d, (126, 220, 354, 265), 16, mint)
            label(d, 240, 242, f"Password   {music.pin}", 21, INK, True, "mm")
        elif music.web:
            title, hint = "Spotify on Mona", "↑  Browse  ·  Hold Mic to request a song"
        elif track.connected:
            title, hint = "Connected to Spotify", "Press play on your phone"
        else:
            title = "Choose Mona in Spotify"
            hint = "Open Devices on your phone on the same Wi-Fi."
        label(d, 240, 159, title, 23, WHITE, True, "mm")
        label(d, 240, 194, hint, 18, PAPER, False, "mm", 443)
        footer(d, ("↓  Web player" if music.web_enabled else "↓  Spotify Connect") if music.airplay else "↓  iPhone AirPlay", "Back  ·  Apps")
        return
    stamp(im, 1, 78, 105, 4)
    label(d, 157, 75, "Playing" if track.playing else "Paused", 15, mint, True)
    label(d, 157, 106, track.title, 25, WHITE, True, maxw=306)
    label(d, 157, 138, track.artist, 18, PAPER, maxw=306)
    if track.duration:
        panel(d, (29, 177, 451, 183), 3, "#506a62")
        pos = min(track.position, track.duration)
        end = 29 + round(422 * pos / max(1, track.duration))
        panel(d, (29, 177, end, 183), 3, mint)
        dot(d, end, 180, WHITE, 5)
        for x, secs, anchor in ((29, pos, "lm"), (451, track.duration, "rm")):
            label(d, x, 202, f"{secs // 60}:{secs % 60:02d}", 14, PAPER, anchor=anchor)
    else:
        d.line((28, 185, 452, 185), "#506a62", 2)
    if not track.controls:
        label(d, 240, 230, "Control playback on your iPhone", 19, mint, True, "mm")
        footer(d, "Undo  ·  Disconnect", "Back  ·  Apps")
        return
    label(d, 29, 243, "← Prev", 18, PAPER, True)
    panel(d, (164, 220, 316, 266), 23, mint)
    label(d, 240, 243, "↵  Pause" if track.playing else "↵  Play", 20, INK, True, "mm")
    label(d, 451, 243, "Next →", 18, PAPER, True, "rm")
    footer(d, "↑ Browse   ·   Hold Mic to search" if music.web else "Undo  ·  Disconnect", "Back  ·  Apps")


def dashboard_panel(im, d, app):
    stamp(im, 3, 30, 22, 2)
    label(d, 55, 23, "PostHog", 21, INK, True)
    if app.adding:
        region = ("eu", "us")[app.region]
        label(d, 240, 80, "Connect a project", 24, PLUM, True, "mm")
        label(d, 240, 124, f"{region}.posthog.com/device" if app.code else f"←   {region.upper()} Cloud   →",
              20, PLUM, True, "mm")
        if app.code:
            label(d, 240, 175, app.code, 35, ROSE, True, "mm")
        label(d, 240, 226, app.message or "Approve read-only access in your browser.", 17, DIM, anchor="mm")
        footer(d, "Waiting for approval" if app.code else "↵  Get code", "Back  ·  Cancel")
        return
    label(d, 460, 23, f"{app.index + 1} / {len(app.folders)}", 16, DIM, True, "rm")
    label(d, 20, 67, app.name, 23, PLUM, True, maxw=293)
    label(d, 458, 67, "Last 24 hours", 16, DIM, False, "rm")
    if app.message:
        label(d, 240, 173, app.message, 19, DIM, True, "mm")
    elif app.data:
        for i, title in enumerate(("Events", "People", "Pageviews")):
            x = 20 + i * 150
            label(d, x, 111, title, 16, DIM)
            label(d, x, 143, f"{app.data[i]:,}", 28, PLUM, True, maxw=140)
        bars = app.data[3:]
        peak = max(1, *bars)
        for i, value in enumerate(bars):
            x = 20 + 37 * i
            height = round(68 * value / peak)
            d.rectangle((x, 238 - height, x + 30, 238), ROSE if i == 11 else "#a188cd")
        label(d, 20, 260, "Events per 2 hours", 14, DIM)
        label(d, 458, 260, "Now", 14, DIM, anchor="rm")
    footer(d, "← →  Project    ↵  Refresh", "Undo  ·  Add")
