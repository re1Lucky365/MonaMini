"""Open proxy of the shell. Test the real stack, the elbow and all four screws."""
from build import *
# Keep the front glass datum, hole height and the column-to-display clearances.
test=rr(X,Y,1.20,4.05,104.,82.,6.)
test-=rr(X,Y,0,4.0,89.,60.,2.5)
# Add a 1.20 mm front lip. No need for the rest of the decorative bezel.
test+=rr(X,Y,4.0,5.2,104.,82.,6.)
test-=rr(X,Y,3.9,6.,83.5,54.4,7.4)
for x,y in fasteners:test+=column(x,y)
# At the socket edge the actual cavity shrinks toward the rear. Model the
# same flat side profile to Z -28.3, including clearance past the corner.
test+=box(-76.35,-60,-23,43,1.25,5.2)
test+=extrude(Pos(0,-23,0)*(Plane.XZ*Polygon(
    (-76.35,1.45),(-74.5,1.45),(-74.5,-6),(-74.1,-14.8),
    (-70.4625,-28.3),(-72.3125,-28.3),(-75.95,-14.8),(-76.35,-6),
    align=None)),amount=66,dir=(0,1,0))
# Small notch on the USB side of the top edge marks the shifted corner.
test-=cy(-45.5,47.25,0.,6.,1.55)
save('test',test.clean(),'00 Fit - screen and upward USB',Rot(X=180))
