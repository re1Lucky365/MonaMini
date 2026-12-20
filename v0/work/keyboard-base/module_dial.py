"""Replacement knob and insert for the left-shifted Mona keyboard shell, in mm.

Nominal KY-040-style breakout. The board footprint and shaft lengths must
be confirmed on the physical part. The connector points towards the monitor.
"""
from ky040_knob import KNOB_H, KNOB_R, SHAFT_D, SOCKET_DEPTH, grip_ring, knob
from build123d import Align, Cone, Cylinder, Plane, Polygon, Pos, RectangleRounded, Rot, extrude, loft

BUSH_D = 7.0
SHAFT_OFFSET_X = -1.55
PLATE_W, PLATE_L = 22.0, 34.0
PLATE_T = 2.0
COLLAR_DROP = 2.2

def cyl(x, y, lo, hi, radius):
    return Pos(x, y, lo) * Cylinder(radius, hi-lo, align=(Align.CENTER,Align.CENTER,Align.MIN))

def insert():
    panel = extrude(RectangleRounded(PLATE_W, PLATE_L, 3), amount=PLATE_T)
    # Lower the wider PCB and its header below the two existing shell screw bosses.
    panel += cyl(SHAFT_OFFSET_X, 0, -COLLAR_DROP, .1, 6.45)
    panel -= cyl(SHAFT_OFFSET_X, 0, -COLLAR_DROP-1, 3, (BUSH_D + .4)/2)
    panel -= cyl(SHAFT_OFFSET_X, 0, 1.35, 3, 6.55)  # Reclaim thread for washer and nut.
    # Two local pockets in the underside clear a small locating ear if fitted.
    for y in (-6., 6.):
        pocket = Pos(SHAFT_OFFSET_X,y,-COLLAR_DROP-.1) * RectangleRounded(4.2,3.0,.45)
        panel -= extrude(pocket,amount=1.35)
    for y in (-13., 13.):
        panel -= cyl(0, y, -1, 3, 1.14)
        panel -= Pos(0,y,.85) * Cone(1.14,2.29,1.15,align=(Align.CENTER,Align.CENTER,Align.MIN))
    return panel
