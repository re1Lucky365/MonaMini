"""Measure actual front edges from the exported STEP files."""
from build import *
from geometry import CX,CY,VIEW_W,VIEW_H,RECESS,CREAM,PINK,ROLLOVER
case=import_step(next((out/'CAD').glob('02*.step')))
pink=import_step(next((out/'CAD').glob('03*.step')))
assert case.is_valid and pink.is_valid
def rectangle(wire):
    b=wire.bounding_box()
    return np.array([b.min.X,b.max.X,b.max.Y,b.min.Y])
def check(r,s):
    assert np.allclose(r,s,atol=.002), (r,s)
front=case.faces().sort_by(Axis.Z)[-1]
front=max([f for f in case.faces() if abs(f.bounding_box().min.Z-7.6)<1e-4],key=lambda f:f.area)
rim,seat=map(rectangle,sorted(front.wires(),key=lambda w:w.length,reverse=True)[:2])
outer,inner=map(rectangle,sorted(section(pink,Plane.XY.offset(4.59)).wires(),key=lambda w:w.length,reverse=True)[:2])
wide=max(section(case,Plane.XY.offset(-1.5)).wires(),key=lambda w:w.length)
# The neck is behind the front, so use the main outer wire at the crown.
width=rectangle(wide)
for desc,measure,ref in [('Pink, all four sides',abs(outer-inner),PINK),
            ('Seating clearance',abs(seat-outer),RECESS),
            ('Cream including seat gap, left/right/top',abs(rim-outer)[:3],CREAM),
            ('Cream including rolled lip, left/right/top',abs(width-outer)[:3],CREAM+ROLLOVER)]:
    print(desc,measure,flush=True)
    check(measure,ref)
check(inner,[CX-VIEW_W/2,CX+VIEW_W/2,CY+VIEW_H/2,CY-VIEW_H/2])
print('Opening',VIEW_W,VIEW_H,'centre',CX,CY)

for z,ref in [(-1.5,142.3),(-8,140.05),(-14,137.4),(-23,133.5),(-38,127.25),(-62,118.45),(-84.2,114.8)]:
    # Exclude the sliding foot from width measurements, sample through speaker centreline between the two slits.
    edge=Edge.make_line((-95,6,z),(80,6,z))
    spans=case.intersect(edge)
    span=max(v.bounding_box().max.X for v in spans)-min(v.bounding_box().min.X for v in spans)
    print('Width at z',z,round(span,3),flush=True)
    check(span,ref)
