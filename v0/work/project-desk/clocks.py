"""Idle clock artwork for the 480 x 320 display."""

from datetime import datetime
from functools import lru_cache

from PIL import Image, ImageDraw

import art


@lru_cache(maxsize=3)
def landscape(style):
    sky = ("#ffc4cd", "#272042")[style]
    pic = Image.new("RGB", (160, 107), sky)
    d = ImageDraw.Draw(pic)
    if style == 0:
        for i, c in enumerate(("#ffccd3", "#ffd7ce", "#ffe0c9", "#ffe8c8", "#ffecce")):
            d.rectangle((0, 16 * i + 10, 160, 107), c)
        d.ellipse((116, 55, 145, 84), "#fff4b2")
        for x, y in [(5, 18), (128, 26), (21, 70), (139, 61)]:
            for u, v, r in [(0, 0, 3), (6, -2, 5), (12, -1, 4), (17, 1, 2)]:
                d.ellipse((x + u - r, y + v - r, x + u + r, y + v + r), "#fff6df")
            d.rectangle((x - 4, y + 2, x + 19, y + 3), "#fff6df")
        for x, y, col in (
            (-31, 77, "#aaceaa"),
            (96, 73, "#aaceaa"),
            (26, 83, "#90c39e"),
            (-59, 83, "#76ac91"),
            (89, 86, "#6aaa92"),
        ):
            d.ellipse((x, y, x + 124, y + 60), col)
        for x, y in (
            (8, 88),
            (18, 98),
            (34, 93),
            (43, 100),
            (68, 93),
            (92, 100),
            (116, 90),
            (134, 97),
            (150, 85),
        ):
            d.line((x, y, x, y + 6), "#407b68")
            d.line((x, y + 5, x + 2, y + 3), "#407b68")
            art.flower(d, x, y)
    elif style == 1:
        for i, c in enumerate(("#332653", "#423266", "#614277", "#97618a", "#dc8594")):
            d.rectangle((0, 18 + 16 * i, 159, 106), c)
        d.ellipse((119, 9, 141, 31), "#ffe69d")
        d.ellipse((115, 6, 135, 25), "#272042")
        for i in range(55):
            x, y = (17 + i * 47) % 159, (i * i * 17 + 11 * i + 13) % 91
            if (27 < x < 135 and 22 < y < 78) or (115 < x < 143 and 7 < y < 33):
                continue
            d.point((x, y), "#ffd6bd")
        for x, y in (
            (19, 30),
            (50, 12),
            (101, 18),
            (138, 69),
            (7, 62),
            (77, 82),
            (110, 75),
        ):
            art.star(d, x, y, "#ffeaaa")
        for x, y, c in [
            (-9, 83, "#795589"),
            (65, 88, "#795589"),
            (112, 76, "#795589"),
            (-43, 86, "#413260"),
            (20, 95, "#413260"),
            (98, 85, "#413260"),
        ]:
            d.ellipse((x, y, x + 105, y + 50), c)
        for x, y, h in (
            (0, 97, 10),
            (11, 92, 16),
            (20, 98, 9),
            (92, 98, 8),
            (102, 93, 13),
            (122, 92, 16),
            (141, 87, 20),
            (153, 86, 21),
        ):
            d.rectangle((x, y, x + 10, y + h), "#2e234b")
            for j in (2, 5, 8):
                d.rectangle((x + j, y + 2, x + j + 1, y + 3), "#ffbd8c")
    return pic.resize((480, 320), Image.Resampling.NEAREST)


@lru_cache(maxsize=1)
def vinyl():
    im, d = art.blank(24)
    for inset, colour in (
        (1, "#33223b"),
        (3, "#664762"),
        (4, "#3c2945"),
        (6, "#694562"),
        (7, "#35203e"),
        (8, "#f8849c"),
    ):
        d.ellipse((inset, inset, 23 - inset, 23 - inset), colour)
    d.arc((3, 3, 20, 20), 205, 255, "#a782a0")
    d.arc((3, 3, 20, 20), 28, 60, "#a782a0")
    d.rectangle((11, 11, 12, 12), art.CREAM)
    art.star(d, 20, 4, art.GOLD)
    return im.resize((48, 48), Image.Resampling.NEAREST)


def mini_player(im, d, track, night):
    from view import label

    paper, ink, dim, accent, rail = (
        ("#37284f", "#fff2d7", "#dac3e4", "#ffafbe", "#684e7d")
        if night
        else ("#fff8e7", "#4a2844", "#744e61", "#b53559", "#eddacb")
    )
    # Leave the flowers and rooftops visible on either side of the player.
    d.rounded_rectangle((56, 234, 424, 302), 22, "#261d3b" if night else "#416d61")
    d.rounded_rectangle(
        (56, 230, 424, 298), 22, paper, outline="#ac83a5" if night else ink, width=2
    )
    im.paste(vinyl(), (67, 240), vinyl())
    width = 180 if track.controls else 274
    title = " ".join(track.title.split())
    artist = " ".join(track.artist.split())
    y = 249 if artist else 258
    label(d, 124, y, title, 18, ink, True, maxw=width)
    if artist:
        label(d, 124, 270, artist, 15, dim, maxw=width)
    if track.duration > 0:
        end = 124 + round(width * max(0, min(1, track.position / track.duration)))
        d.rounded_rectangle((124, 284, 124 + width, 287), 2, rail)
        d.rounded_rectangle((124, 284, end, 287), 2, accent)
        d.ellipse((end - 3, 282, end + 3, 289), accent)
    if not track.controls:
        return
    for x, sign in ((328, -1), (399, 1)):
        d.line((x + 6 * sign, 258, x + 6 * sign, 270), ink, width=3)
        d.polygon([(x + 5 * sign, 264), (x - 5 * sign, 257), (x - 5 * sign, 271)], ink)
    d.ellipse((345, 246, 381, 282), accent)
    if track.playing:
        for x in (357, 365):
            d.rounded_rectangle((x, 257, x + 4, 271), 1, paper)
    else:
        d.polygon([(359, 256), (359, 272), (371, 264)], paper)


def clock(now, style=0, track=None):
    from view import label

    im = landscape(style).copy()
    d = ImageDraw.Draw(im)
    ink = ("#522d46", "#ffefcd")[style]
    label(
        d,
        240,
        129 if track else 131,
        now.strftime("%H:%M"),
        96 if track else 102,
        ink,
        True,
        "mm",
    )
    label(
        d, 240, 194 if track else 202, now.strftime("%A, %-d %B"), 22, ink, True, "mm"
    )
    if track:
        mini_player(im, d, track, style)
    return im


def idle(track=None):
    now = datetime.now()
    return clock(now, int(now.hour >= 19 or now.hour < 7), track)
