"""Concealed KY-040 mounting geometry, relative to the dial axis, in mm.

The five-pin header points towards the monitor (+Y). The module is rotated
180 degrees from the user's component-side photo with the header pointing down.
"""
from build123d import Align, Box, Cylinder, Pos, RectangleRounded, extrude

# Photo estimates, referenced to the five-pin header pitch and nominal PCB size.
HOLES = ((8.4, -5.2), (8.4, 8.6))
PCB_FACE = -11.2
PILOT_END = -5.5
PILOT_D = 1.65
BARREL_HOLE_D = 8.0
POST_R = 2.5


def cylinder(x, y, bottom, top, radius):
    return Pos(x, y, bottom) * Cylinder(
        radius, top - bottom, align=(Align.CENTER, Align.CENTER, Align.MIN)
    )


def mount(shell, at):
    # Truncate the inside edges of the posts to give the encoder can clearance.
    outer_strip = Pos(6.5, -12, PCB_FACE) * Box(6, 24, 12, align=(Align.MIN,) * 3)
    for x, y in HOLES:
        post = cylinder(x, y, PCB_FACE, -1.0, POST_R) & outer_strip
        shell += at * post
        shell -= at * cylinder(x, y, PCB_FACE - .1, PILOT_END, PILOT_D / 2)
    shell -= at * cylinder(0, 0, -5, 1, BARREL_HOLE_D / 2)
    shell -= at * cylinder(0, 0, -.75, 1, 6.55)
    # Space for the can's locating ear on either side, concealed below the deck.
    for y in (-6., 6.):
        pocket = Pos(0, y, -4.5) * RectangleRounded(4.2, 3.0, .45)
        shell -= at * extrude(pocket, amount=2.7)
    return shell
