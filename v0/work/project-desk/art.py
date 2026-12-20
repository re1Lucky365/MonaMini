"""Small pixel drawings for Mona. All sprites scale at integer increments."""

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

INK = "#432740"
CREAM = "#fff9e8"
GOLD = "#ffcf59"
ROSE = "#e54876"


def outline(im, color=INK):
    border = Image.new("RGBA", im.size, color)
    border.putalpha(im.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    border.alpha_composite(im)
    return border


def blank(n):
    im = Image.new("RGBA", (n, n))
    return im, ImageDraw.Draw(im)


def star(d, x, y, color):
    d.line((x - 2, y, x + 2, y), color)
    d.line((x, y - 2, x, y + 2), color)


def flower(d, x, y):
    for dx, dy in ((-2, 0), (2, 0), (0, 2), (0, -2)):
        d.ellipse((x + dx - 1, y + dy - 1, x + dx + 1, y + dy + 1), CREAM)
    d.ellipse((x - 1, y - 1, x + 1, y + 1), "#ff9948")


def folder():
    im, d = blank(32)
    d.rounded_rectangle((3, 5, 14, 13), 2, "#ffb04c")
    d.rectangle((5, 6, 11, 6), "#ffeaa0")
    d.rounded_rectangle((3, 8, 27, 25), 2, "#db7550")
    d.rounded_rectangle((5, 11, 26, 20), 1, CREAM, INK)
    d.rounded_rectangle((7, 9, 25, 17), 1, "#fffdf1", INK)
    d.line((10, 11, 17, 11), "#d8bdd1")
    d.polygon(
        [
            (2, 14),
            (3, 13),
            (14, 13),
            (16, 12),
            (28, 12),
            (29, 13),
            (27, 25),
            (26, 26),
            (5, 26),
            (4, 25),
        ],
        "#ffab49",
        INK,
    )
    d.polygon([(3, 14), (14, 14), (16, 13), (28, 13), (26, 23), (5, 23)], GOLD)
    d.line((4, 14, 13, 14), "#fff39b")
    d.line((17, 13, 27, 13), "#fff39b")
    d.line((5, 16, 5, 17), CREAM)
    d.line((6, 19, 6, 19), CREAM)
    for x, y in ((20, 17), (23, 17), (20, 20), (23, 20)):
        d.ellipse((x - 2, y - 2, x + 1, y + 1), CREAM)
    d.ellipse((19, 17, 22, 20), ROSE)
    return im


def record():
    im, d = blank(32)
    d.ellipse((3, 3, 28, 28), "#119367")
    d.ellipse((3, 3, 28, 26), "#38df89")
    d.arc((4, 4, 27, 27), 205, 286, "#99ffb7")
    d.line((6, 10, 7, 9), CREAM)
    d.point((9, 7), CREAM)
    # Three tapered sound waves on the green disc.
    for x, y, n, w in [(6, 11, 19, 3), (8, 16, 15, 2), (9, 20, 12, 2)]:
        for i in range(n):
            h = y + round(7 * (i / (n - 1) - 0.39) ** 2)
            d.line((x + i, h, x + i, h + w - 1), "#202236")
    return im


def controller():
    im, d = blank(32)
    cable = [(15, 10), (15, 6), (13, 4), (10, 4), (8, 2)]
    d.line(cable, "#9e81c1", 1)
    d.rounded_rectangle((7, 8, 12, 11), 1, "#8772c1", INK)
    d.rounded_rectangle((19, 8, 24, 11), 1, "#8772c1", INK)
    for dy, color in ((2, "#8366bd"), (0, "#c3afff")):
        d.polygon(
            [
                (x, y + dy)
                for x, y in [
                    (2, 21),
                    (4, 12),
                    (7, 10),
                    (24, 10),
                    (27, 12),
                    (29, 21),
                    (28, 24),
                    (25, 25),
                    (23, 24),
                    (20, 21),
                    (11, 21),
                    (8, 24),
                    (6, 25),
                    (3, 24),
                ]
            ],
            color,
        )
    d.line([(4, 18), (5, 13), (7, 11), (24, 11), (26, 13)], "#f5e6ff")
    d.line((9, 13, 9, 19), INK, 3)
    d.line((6, 16, 12, 16), INK, 3)
    d.point((9, 16), "#a482ce")
    for x, y, col in ((20, 17, "#ff689a"), (24, 14, GOLD)):
        d.ellipse((x - 2, y - 2, x + 2, y + 2), col, INK)
        d.point((x, y - 1), CREAM)
    d.rectangle((14, 19, 15, 19), INK)
    d.rectangle((17, 19, 18, 19), INK)
    return im


def chart():
    im, d = blank(16)
    for x, y, c in ((2, 9, "#9674d7"), (6, 6, ROSE), (10, 3, "#ff9a38")):
        d.rectangle((x, y, x + 2, 12), c)
    return im


def gear():
    im, d = blank(16)
    d.ellipse((3, 3, 12, 12), "#9886ca")
    for x, y in ((6, 2), (6, 11), (2, 6), (10, 6)):
        d.rectangle((x, y, x + 3, y + 2), "#9886ca")
    for x in (3, 10):
        for y in (3, 10):
            d.rectangle((x, y, x + 2, y + 2), "#9886ca")
    d.ellipse((5, 5, 10, 10), CREAM, INK)
    return im


def alarm():
    im, d = blank(16)
    for x in (2, 10):
        d.ellipse((x, 2, x + 3, 5), GOLD)
        d.rectangle((x + 1, 12, x + 2, 13), INK)
    d.ellipse((2, 3, 13, 13), "#ff8c9d", INK)
    d.ellipse((4, 5, 11, 11), CREAM)
    d.line((7, 6, 7, 8, 9, 9), INK)
    d.point((7, 8), ROSE)
    return im


def bug():
    im, d = blank(32)
    for x, y in ((5, 20), (10, 18), (15, 20), (20, 18)):
        d.ellipse((x - 3, y - 3, x + 3, y + 3), "#7ed570", INK)
        d.line((x - 1, y - 2, x, y - 2), "#e5fc9e")
    d.ellipse((17, 9, 29, 21), "#bfea7e")
    d.line((21, 9, 19, 6), INK)
    d.line((25, 9, 27, 6), INK)
    for x in (21, 26):
        d.line((x, 13, x, 15), INK)
        d.line((x - 1, 16, x, 16), "#ff8d8d")
    d.line((23, 17, 24, 17), INK)
    flower(d, 18, 6)
    return im


def cards():
    im, d = blank(32)
    for x, y, c in ((4, 4, "#a392ee"), (13, 9, "#ff86ab")):
        d.rounded_rectangle((x, y, x + 13, y + 18), 2, c, INK)
        d.rounded_rectangle((x + 1, y + 1, x + 12, y + 17), 2, outline=CREAM)
        flower(d, x + 7, y + 9)
    return im


@lru_cache(maxsize=20)
def icon(name, scale):
    sprite = outline((folder, record, controller, chart, gear, bug, cards, alarm)[name]())
    return sprite.resize(
        (sprite.width * scale, sprite.height * scale), Image.Resampling.NEAREST
    )


@lru_cache(maxsize=1)
def meadow():
    im = Image.new("RGB", (160, 80), "#ffe7cd")
    d = ImageDraw.Draw(im)
    for y, color in enumerate(("#ffc8cf", "#ffd0cc", "#ffd8cc", "#ffe0cd")):
        d.rectangle((0, 10 * y, 159, 10 * y + 9), color)
    for x, y in ((-5, 13), (42, 18), (91, 7), (141, 21), (17, 37), (104, 38)):
        for i, width in enumerate((4, 6, 7, 10, 13, 14)):
            d.line((x - width, y + i, x + width, y + i), "#fff2de")
    for x, y in ((12, 7), (49, 30), (57, 6), (103, 24), (143, 5), (154, 29)):
        star(d, x, y, CREAM)
    for x, y, c in (
        (-23, 54, "#abcdab"),
        (91, 55, "#a7cfb0"),
        (24, 58, "#88bc9b"),
        (-46, 60, "#74b49a"),
        (113, 57, "#74b49a"),
    ):
        d.ellipse((x, y, x + 103, y + 67), c)
    for x, y in ((7, 58), (21, 71), (13, 75), (143, 59), (151, 70), (137, 74)):
        d.line((x, y, x, y + 5), "#508776")
        d.line((x, y + 5, x + 2, y + 3), "#508776")
        flower(d, x, y)
    return im.resize((480, 240), Image.Resampling.NEAREST)
