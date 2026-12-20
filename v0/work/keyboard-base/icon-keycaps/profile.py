"""Mona's tapered cap and the original MX socket in assembly coordinates (mm)."""
from build123d import Align, Cylinder, Pos, Polygon, RectangleRounded, extrude, loft

# The orange sample has a nearly square skirt and a longer, narrower touch surface.
# Heights are relative to the switch plate. X follows the keyboard rows.
rings = [
    (4.78, 17.74, 17.74, .44),
    (5.08, 17.95, 17.95, .50),
    (7.40, 17.28, 17.38, .81),
    (9.98, 16.03, 16.65, 1.12),
    (11.80, 14.83, 16.09, 1.34),
    (13.80, 13.28, 15.51, 1.55),
    (13.98, 13.09, 15.39, 1.48),
    (14.10, 12.84, 15.17, 1.37),
    (14.15, 12.56, 14.90, 1.24),
]

def loft_rounded(levels):
    return loft([Pos(0,0,z)*RectangleRounded(w,h,r) for z,w,h,r in levels],ruled=True)
def cross(width,web):
    a,b=web/2,width/2
    return Polygon((-a,-b),(a,-b),(a,-a),(b,-a),(b,a),(a,a),(a,b),(-a,b),
                   (-a,a),(-b,a),(-b,-a),(-a,-a),align=None)

# Follow the original switch cavity up to 5.20 mm above the skirt. The last
# section narrows with the new shoulders to keep material behind each side.
inner = [
    (4.0, 16.5, 16.5, 1.12),
    (4.86, 16.2, 16.2, 1.10),
    (9.98, 14.2655, 14.0076, 1.3579),
    (12.8, 12.18, 12.8, 1.50),
]
cap = loft_rounded(rings) - loft_rounded(inner)
sleeve = Pos(0,0,6.545) * Cylinder(2.95,6.55,align=(Align.CENTER,Align.CENTER,Align.MIN))
socket = extrude(Pos(0,0,6.45)*cross(4.26,1.42),amount=4.25)
lead_in = loft([Pos(0,0,z)*cross(w,t) for z,w,t in [(6.48,4.66,1.82),(6.82,4.26,1.42)]],ruled=True)
cap += sleeve - socket - lead_in

