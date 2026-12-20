"""Check the cream corner radii and clearance through all 34 side slots."""
from build import *
from geometry import FRONT_R,ROLLOVER
case=import_step(next((out/'CAD').glob('02*.step')))
for z,expected in [(7.6,FRONT_R),(-1.5,FRONT_R+ROLLOVER)]:
    wire=max(section(case,Plane.XY.offset(z)).wires(),key=lambda w:w.length)
    radii=[e.radius for e in wire.edges() if e.geom_type==GeomType.CIRCLE]
    print('Front plane',z,'corner radii',radii,flush=True)
    assert len(radii)==4 and all(abs(r-expected)<.002 for r in radii)
# Ray checks through the stiffer angled walls and out the grille.
for n in (-1,1):
    for k in range(-8,9):
        for dz in [0,slot_length(k)/2-1.5,1.5-slot_length(k)/2]:
            y=SY+k*PITCH
            ray=Edge.make_line((X+49*n,y,SZ+dz),(X+79*n,y,SZ+dz))
            assert not case.intersect(ray),(n,k,dz)
print('Both speaker grilles open across all 34 slots')
