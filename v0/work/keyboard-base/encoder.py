"""A removable panel insert for a Bourns PEC11R-4215F-S0024, in deck-local mm."""
from math import cos, pi, sin
from build123d import Align, Cone, Plane, Pos, RegularPolygon, Rot, loft

X, Y = 45.5, 26.525
def mount_pocket(case, shell, x, y):
    roundrect, cyl = case.rounded, case.cylinder
    at = case.DECK * Pos(x,y,0)
    for y in (-13.,13.):
        shell += at * cyl(0,y,-7.7,-2.0,3.4)
    shell -= at * roundrect(22.6,34.6,3.3,0,0,-2.1,2)
    shell -= at * roundrect(16.4,18.4,2.,0,0,-10,2)
    for y in (-13.,13.):
        shell -= at * cyl(0,y,-7.8,0,.82)
    return shell, at

def build(case, shell):
    roundrect, cyl, box = case.rounded, case.cylinder, case.box
    shell, at = mount_pocket(case, shell, X, Y)
    insert = roundrect(22.,34.,3.,0,0,0,2.)
    insert -= cyl(0,0,-1,3,3.65)
    for y in (-13.,13.):
        insert -= cyl(0,y,-1,3,1.14)
        insert -= Pos(0,y,.85) * Cone(1.14,2.29,1.15,align=(Align.CENTER,Align.CENTER,Align.MIN))
    # Faceted grip. The stepped opening clears the mounting nut and the round section of shaft.
    knob=loft([Pos(0,0,z)*RegularPolygon(radius=r,side_count=32)
               for z,r in [(0,9.1),(.65,9.8),(10.8,9.8),(12.1,8.5)]],ruled=True)
    knob-=cyl(0,0,-1,4.4,6.45)
    knob-=cyl(0,0,4.3,5.8,3.23)
    d_bore=cyl(0,0,5.7,11.15,3.18) & box(-4.,1.65,-4.,4.,5.7,11.15)
    knob-=d_bore
    # Optional short M3 set screw bears against the D flat.
    knob-=Pos(0,0,8.3)*Rot(Y=90)*cyl(0,0,0,11.,1.25)
    return shell, insert, knob, at

def verify(case, clear, shell, insert, knob, at, caps, floor, upper):
    installed=at*Pos(0,0,-2.1)*insert
    clear('encoder insert against shell',shell,installed)
    # Datums include the nut/washer and body pins, with room for a bent wire.
    body=at*case.box(-7.2,7.2,-8.2,8.2,-18.1,-2.1)
    nut=at*case.cylinder(0,0,-.1,2.65,6.2)
    for part in (shell,floor,upper):
        clear('encoder body with solder leads',body,part)
        clear('encoder nut',nut,part)
    for z in (.9,1.7):
        mounted=at*Pos(0,0,z)*knob
        for obs in [shell,installed,nut,upper]+caps:
            clear('rotary knob, including push travel',mounted,obs)
    print('Removable M7 insert, encoder and printed knob clear including full push travel',flush=True)
