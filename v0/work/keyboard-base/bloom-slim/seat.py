"""Verify new trim rests on all four sides and retains the screen clearance."""
from assembly import *
from pathlib import Path
def boundaries(s,z):
    return sorted(section(s,Plane.XY.offset(z)).wires(),key=lambda wire:wire.length,reverse=True)
def box2(w):
    bounds=w.bounding_box()
    return np.array([bounds.min.X,bounds.max.X,bounds.min.Y,bounds.max.Y])
# The outside loop at the chamfered bottom of the trim is its smallest footprint.
foot=box2(boundaries(ring,4.0)[0])
shoulder=box2(boundaries(body,3.7)[1])
lands=(foot-shoulder)*np.array([-1,1,-1,1])
print('Contact widths at straight edges in mm, L/R/B/T',lands,flush=True)
assert min(lands)>=5.,lands
gap=3.30-glass.bounding_box().max.Z
print('Nominal gap between the new shoulder and modelled glass', round(gap,3),'mm')
assert gap>.499
clear('display shoulder',body,glass)
clear('trim on shoulder',ring,body)
clear('open throat',body,rr(WINDOW_X,WINDOW_Y,2.93,10.,71.28,47.48,1.75))
clear('new trim throat',ring,rr(WINDOW_X,WINDOW_Y,2.93,10.,71.28,47.48,1.75))
assert not failures
prior=base/'bloom-classic/qa/data'
for name in ['speaker','badge','panel','carrier']:
    file=name+'.brep'
    assert (tmp/'data'/file).read_bytes()==(prior/file).read_bytes()
print('Classic speaker, flower, back panel and Pi carrier unchanged.')
