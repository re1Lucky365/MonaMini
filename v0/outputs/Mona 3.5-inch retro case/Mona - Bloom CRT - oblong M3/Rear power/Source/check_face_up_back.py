"""Check the face-up print against the unchanged shell, electronics and cable."""
from assembly import *
from face_up_back import make_back
from vents import area
part=get('faceup')
for item in [body,carrier,*speakers,*frames,*cover_screws,*screws,wire,cable(2.4)]:
    clear('face-up rear fit',part,item)
for t in (1,5,15,35,55,80):
    clear('cable as cover lifts',Pos(0,0,-t)*part,cable(2.4))
for dy in (0.,1.,1.5,2.,2.5,3.,4.,6.,9.):
    clear('cord drop',Pos(0,dy,-10.)*part,cy(-38.5,-47.45,-113.,-86.,2.6))
print('Original housing, cable, speaker bodies, frames and fixings clear.')
for x,y in rearfix:
    clear('recess',part,cy(x,y,-85.5,-82.251,3.149))
    clear('shank',part,cy(x,y,-82.26,-80.75,1.499))
    ring=cy(x,y,-82.249,-80.751,2.74)-cy(x,y,-82.25,-80.75,1.501)
    assert abs((part & ring).volume-ring.volume)<.001
print('Six seats at the original depth. M3 × 6 extends 4.5 mm into the shell.')
original=make_panel()
outer=box(X-60,X+60,Y-60,Y+60,-86,-82.5)
a=part & outer
b=original & outer
assert abs(a.volume-b.volume)<.001
assert abs(a.volume-(a & b).volume)<.001
print('Identical exterior to 3 mm depth. Open area of vents',round(area('Daisies'),2),'mm2.')
for title,group in [('speaker',speakers),('frame',frames)]:
    print(title,'minimum nominal distances', [round(part.distance_to(obj),3) for obj in group])
