"""Removable anti-rotation liner. Light slip fit around the screen edges."""
from build import *
# Centered on the same 89 x 60 glass pocket as the cage and the print gauge.
inner=(86.6,57.6)
outer=(88.6,59.6)
liner=rr(X,Y,1.6,4.,*outer,2.45)-rr(X,Y,1.,5.,*inner,1.15)
save('guide',liner,'03 Optional LCD centring shim')
for n in ('body','test','ring','carrier'):
    part=import_brep(tmp/'data'/(n+'.brep'))
    overlap=part.intersect(liner)
    assert sum(t.volume for t in overlap.solids()) < 0.001,n
glass=rr(X,Y,1.6,2.8,86.,57.,1.)
assert sum(t.volume for t in glass.intersect(liner).solids())<0.001
print('Ring clears the 86 x 57 glass proxy, fixture, shell and bezel.')
