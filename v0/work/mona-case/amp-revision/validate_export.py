from pathlib import Path
from math import radians,cos,sin
import sys,numpy as np,trimesh
from build123d import import_step
root=Path(sys.argv[1])
m=trimesh.load_mesh(root/'keyboard-shell.stl')
m.apply_translation([0,0,2.8])  # print transform puts shell bottom at Z=0
t=radians(15)
section=m.section(plane_normal=[0,-sin(t),cos(t)],plane_origin=[0,.75*sin(t),23-.75*cos(t)])
assert section is not None
centres=[]
for curve in section.discrete:
    v=(curve[:,1]*cos(t)+(curve[:,2]-23)*sin(t))
    if abs(np.ptp(curve[:,0])-14.1)<.03 and abs(np.ptp(v)-14.1)<.03:
        centres.append([round((curve[:,0].max()+curve[:,0].min())/2,2),round((v.max()+v.min())/2,2)])
assert sorted(centres)==sorted([[x,y] for x in (-42.5,-20.5,1.5,23.5) for y in (17,36.05)]),centres
print('Independent STL slice: eight 14.1 mm switch openings; centres', sorted(centres))
step=import_step(root/'Mona desktop enclosure.step')
assert len(step.solids())==12 and step.is_valid
print('STEP round-trip: 12 solids. Six primary parts, two skids and four spacers.')
