"""Fit circles to actual exported vertices. Check positions in the assembly frame."""
from pathlib import Path
from zipfile import ZipFile
import os, re, json, sys, numpy as np
out=Path(__file__).resolve().parents[3]/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Rear power'
upright='--upright' in sys.argv
bundle=out/('Mona - upright - 3mm holes.3mf' if upright else 'Mona - face down on raft - 3mm holes.3mf')
part=out.parent/'Pi carrier - full posts/Print/03 Pi carrier - full posts B.3mf'
def verts(p,idx,origin,sign):
    with ZipFile(p) as z:
        s=z.read('3D/Objects/object_%s.model'%idx)
    a=np.asarray(re.findall(rb'<vertex x="(.*?)" y="(.*?)" z="(.*?)"',s),float)
    return a*np.asarray(sign)+np.asarray(origin)
board=verts(part,1,(-9.5,6.,-25.95),(1,1,1))
if upright:
    case=verts(bundle,1,(0,0,0),(1,1,1))[:,[1,2,0]]+(-9.5,1.95,-39.2)
else:
    case=verts(bundle,1,(-9.5,1.95,-39.2),(1,-1,-1))
panel=verts(bundle,2,(-9.5,6.,-83.125),(1,1,1))
def check(a,x,y,z):
    # Pick all edge vertices in a 0.2 mm band around the expected circle.
    xy=a[(abs(a[:,2]-z)<.005)&(abs(np.hypot(a[:,0]-x,a[:,1]-y)-1.5)<.20),:2]
    if len(xy)<40:raise ValueError((x,y,z,len(xy)))
    u,v,c=np.linalg.lstsq(np.column_stack((2*xy,np.ones(len(xy)))),(xy**2).sum(axis=1),rcond=None)[0]
    r=(u*u+v*v+c)**.5
    assert max(abs(np.hypot(xy[:,0]-u,xy[:,1]-v)-r))<.005
    assert abs(r-1.5)<.001 and np.hypot(u-x,v-y)<.002
    return np.array([u,v,2*r])
for a,z,z2,pts in [(board,-28.3,-28.3,[(-38.5,-29.5),(-55.5,41),(36.5,-29),(36.5,41)]),
                   (panel,-80.75,-80.75,[(x,y) for y in (-47.15,59.15) for x in (-49.25,-9.5,30.25)])]:
    for x,y in pts:
        b=check(a,x,y,z)
        h=check(case,x,y,z2)
        assert max(abs(b-h))<.002
        print('centre, diameter',b.round(3),'case',h.round(3))
def plate(p,i,raft):
    with ZipFile(p) as z:
        g=z.read('Metadata/plate_%s.gcode'%i)
    height=None
    bottom=set()
    for line in g.split(b'\n'):
        if line.startswith(b'; Z_HEIGHT:'):height=float(line.split()[-1])
        if height and line.startswith(b'; FEATURE: '):
            feature=line[11:].decode().strip()
            if height<=.21:bottom.add(feature)
            if not feature.startswith(('Support','Brim','Skirt')):
                assert (raft and height>=1.19 and bottom=={'Support'}) or (not raft and height<.21)
                print(p.name,i,'first model layer Z',height,'mm. First feature',feature)
                return
    raise ValueError('No part on plate')
plate(bundle,1,not upright)
plate(bundle,2,False)
plate(out/'Print/00 Fit - raft and M3 screws.3mf',1,True)
