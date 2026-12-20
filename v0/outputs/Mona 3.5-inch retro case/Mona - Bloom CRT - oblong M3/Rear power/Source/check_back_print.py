"""Compare the new rear plate to the existing upright print in assembly coordinates."""
from pathlib import Path
from zipfile import ZipFile
import json, re, os, numpy as np
from collections import defaultdict
out=Path(__file__).resolve().parents[3]/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Rear power'
housing=out/'Mona - upright - 3mm holes.3mf'
cover=out/'Print/04B Daisies - outside up - 3mm holes.3mf'
def xyz(p,n):
    with ZipFile(p) as z:
        s=z.read('3D/Objects/object_%s.model'%n)
    return np.asarray(re.findall(rb'<vertex x="(.*?)" y="(.*?)" z="(.*?)"',s),float)
shell=xyz(housing,1)[:,[1,2,0]]+(-9.5,1.95,-39.2)
old=xyz(housing,2)+(-9.5,6.,-83.125)
new=xyz(cover,1)*(1,-1,-1)+(-9.5,6.,-83.125)
def fit(a,x,y,z,r):
    xy=a[(abs(a[:,2]-z)<.005)&(abs(np.hypot(a[:,0]-x,a[:,1]-y)-r)<.05),:2]
    assert len(xy)>40
    u,v,c=np.linalg.lstsq(np.column_stack((2*xy,np.ones(len(xy)))),(xy**2).sum(axis=1),rcond=None)[0]
    radius=(u*u+v*v+c)**.5
    assert abs(radius-r)<.001 and np.hypot(u-x,v-y)<.002
    return np.array([u,v,2*radius])
for x in (-49.25,-9.5,30.25):
    for y in (-47.15,59.15):
        xyzs=[fit(m,x,y,-80.75,1.5) for m in (shell,old,new)]
        assert max(np.ptp(xyzs,axis=0))<.002
        fit(new,x,y,-85.5,3.15)
        fit(new,x,y,-82.25,3.15)
        print('Shell, original cover, face-up cover agree at',x,y,'diameter',round(xyzs[-1][2],4))
fit(new,-38.5,-47.45,-85.5,3.20)
fit(new,-38.5,-47.45,-80.75,3.20)
z=0; f=None; x=y=0; bridges=defaultdict(list); features=defaultdict(set)
with ZipFile(cover) as a:
    assert a.testzip() is None
    g=a.read('Metadata/plate_1.gcode').decode()
    cfg=json.loads(a.read('Metadata/project_settings.config'))
    print('Bridge angle',cfg['bridge_angle'])
for l in g.splitlines():
    if l.startswith('; Z_HEIGHT: '): z=float(l.split()[-1])
    if l.startswith('; FEATURE: '):
        f=l[11:]
        if z:features[z].add(f)
    if l.startswith(('G1 ','G2 ','G3 ','G0 ')):
        d={k:float(v) for k,v in re.findall(r'\b([XYE])([-0-9.]+)',l.split(';')[0]) if v!='-'}
        xx=d.get('X',x); yy=d.get('Y',y)
        if f=='Bridge' and d.get('E',0)>0 and (x,y)!=(xx,yy):bridges[z].append((round(float(np.hypot(xx-x,yy-y)),3),round(abs(xx-x),3),round(abs(yy-y),3)))
        x=xx;y=yy
assert 'Top surface' in features[max(features)] and 'Bottom surface' in features[min(features)]
assert all('Support' not in v and 'Brim' not in v for v in features.values())
assert max(bridges[min(bridges)])[0]<8.0
print('Top finish at',max(features),'mm. First bridge layer, longest path and components',min(bridges),max(bridges[min(bridges)]))
