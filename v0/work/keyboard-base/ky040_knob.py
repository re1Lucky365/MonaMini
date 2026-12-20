"""Orange KY-040 grip, in millimetres."""
from math import cos, sin, tau
from build123d import Plane, Polygon, Pos, Rot, loft
from encoder_mount import cylinder as cyl

SHAFT_D = 6.0
KNOB_H = 17.4
KNOB_R = 9.8
SOCKET_DEPTH = 16.0

def grip_ring(z, radius):
    # Shallow scallops give the thumb purchase around the entire circumference.
    coords=[]
    for i in range(144):
        angle=tau*i/144
        r=radius-.30*(1-cos(18*angle))/2
        coords.append((r*cos(angle),r*sin(angle)))
    return Plane.XY.offset(z)*Polygon(*coords,align=None)

def knob():
    grip = loft([grip_ring(z,r) for z,r in [(0,9.05),(.8,KNOB_R),(KNOB_H-1.9,KNOB_R),(KNOB_H,8.15)]],ruled=True)
    grip -= cyl(0,0,-1,5.5,6.55)  # Nut and threaded section clear the underside.
    grip -= cyl(0,0,5.4,SOCKET_DEPTH,(SHAFT_D+.4)/2)
    grip -= Pos(0,0,10.0)*Rot(Y=90)*cyl(0,0,0,11,1.25)  # Tap M3 before installing grub screw.
    return grip
