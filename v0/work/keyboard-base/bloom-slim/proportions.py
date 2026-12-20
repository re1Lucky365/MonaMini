"""Compare the new exterior to the original Bloom STEP and measure the bezel fit."""
from build import *
original=import_step(out.parent/'Classic'/'CAD'/'02 Classic shell - face up.step')
case=import_step(next((out/'CAD').glob('02*.step')))
pink=import_step(next((out/'CAD').glob('03*.step')))
assert case.is_valid and pink.is_valid
def rectangle(wire):
    b=wire.bounding_box()
    return np.array([b.min.X,b.max.X,b.max.Y,b.min.Y])
def same(a,b):
    assert np.allclose(a,b,atol=.002,rtol=0), (a,b)
def face_loops(shape):
    largest=max([f for f in shape.faces() if abs(f.bounding_box().min.Z-7.6)<1e-4],key=lambda f:f.area)
    return sorted(largest.wires(),key=lambda w:w.length,reverse=True)
# Compare centres, lengths and bounds of all the original front openings.
old,new=face_loops(original),face_loops(case)
assert len(old)==len(new)
def signature(wire):
    return [*rectangle(wire),wire.length]
old_sig=np.array([signature(w) for w in old[:1]+old[2:]])
new_sig=np.array([signature(w) for w in new[:1]+new[2:]])
from scipy.spatial import cKDTree
err=max(cKDTree(new_sig).query(old_sig)[0].max(),cKDTree(old_sig).query(new_sig)[0].max())
assert err<.002,err
print('Original face, badge and slots. Matching loops',len(new)-1,'maximum deviation in bounds and length',round(err,5),'mm')
edge,seat=map(rectangle,new[:2])
outer,inner=map(rectangle,sorted(section(pink,Plane.XY.offset(4.59)).wires(),key=lambda w:w.length,reverse=True)[:2])
same(abs(seat-outer),.34)
same(abs(edge-outer)[:3],14.05)
same(abs(edge-seat)[:3],13.71)
same(outer,[X-48.35,X+48.35,Y+39.55,Y-39.55])
crown=max(section(case,Plane.XY.offset(-1.5)).wires(),key=lambda w:w.length)
same(abs(rectangle(crown)-outer)[:3],20.05)
print('Overall margins including roll, L/R/top',abs(rectangle(crown)-outer)[:3])
print('New pink trim width and height',outer[1]-outer[0],outer[2]-outer[3])
same(inner,[X+1.65-71.3/2,X+1.65+71.3/2,Y-.70+47.5/2,Y-.70-47.5/2])
print('Bezel seating gap per side',abs(seat-outer))
print('Cream face margins to bezel incl seat gap, left/right/top',abs(edge-outer)[:3])
print('Clear window 71.3 x 47.5 mm at',X+1.65,Y-.70)
# Read the outer width above both grille patterns using an unbroken section.
for z in [7.59,5.15,2.7,.6,-1.5,-5,-10,-14.8,-32.8,-47.,-61.,-68.,-80.]:
    height=Y+41 if z<-36. else Y
    ray=Edge.make_line((-95.,height,z),(80.,height,z))
    def span(shape):
        spans=shape.intersect(ray)
        return [min(v.bounding_box().min.X for v in spans),max(v.bounding_box().max.X for v in spans)]
    ref=span(original)
    got=span(case)
    same(ref,got)
    print('Z',z,'width',round(got[1]-got[0],3),'mm, matches original',flush=True)
