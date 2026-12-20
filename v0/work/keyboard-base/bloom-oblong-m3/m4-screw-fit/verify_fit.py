import sys,os,re,zipfile,math
import numpy as np
from pathlib import Path
import trimesh
kit=Path(os.environ['kit']);rd=Path(os.environ['rd'])/'m4'
old=trimesh.load(next((kit.parent/'Print').glob('01 M4*stl')))
xy=np.array([(x,y) for x in (-18.,18.) for y in (-45.,45.)])
for n,k in enumerate('ABC'):
 m=trimesh.load(kit/f'M4 speaker frame {k}.stl')
 assert np.allclose(m.bounds,old.bounds,atol=.001) and m.is_volume and m.body_count==1
 for mesh in (m,old):
    # Inspect the maximum extent of every cylindrical seating pad and its flat plane.
    for x,y in xy:
        points=mesh.vertices[np.isclose(mesh.vertices[:,2],16.4,atol=.001)]
        r=np.hypot(points[:,0]-x,points[:,1]-y);r=r[r<4.]
        assert abs(r.max()-3.6)<.002
 theta=m.vertices
 depths=[]
 for x,y in xy:
    r=np.hypot(theta[:,0]-x,theta[:,1]-y)
    region=(theta[:,2]>5)&(theta[:,2]<15.4)&(r<2.65)
    low,high=r[region].min(),r[region].max()
    assert abs(high-2.1-.06*n)<.01 and abs(low-1.7211-.06*n)<.01
    depths.append(16.4-theta[(r<2.38)&(theta[:,2]>3.5),2].min())
 assert np.allclose(depths,12.2,atol=.001)
 print(k,'x4 posts, envelope, hole centre spacing 36 x 90, seat Z16.4, depth 12.2, min wall',round(3.6-high,3),'mm',flush=True)
for k in ['quick','test','A','B','C']:
 g=(rd/k/'toolpath.gcode').read_text()
 zfirst,zlast=(.85,3.17) if k=='quick' else (5.20,15.1)
 centers=[(128+12*x,129.5) for x in (-1,0,1)] if k=='quick' else [(128+15*x,130.3) for x in (-1,0,1)] if k=='test' else [(a+x,128+y) for a in (97,159) for x,y in xy]
 data=[[] for _ in centers]; zs=[]
 for line in g.split('; Z_HEIGHT: ')[1:]:
    z=float(line.splitlines()[0])
    if not (zfirst<z<zlast):continue
    xx,yy=np.array([(float(x),float(y)) for s in line.split('; FEATURE: Outer wall')[1:] for x,y in re.findall('^G1 X([.0-9]+) Y([.0-9]+) E[.0-9]',s.split('; FEATURE:')[0],re.M)]).T
    zs.append(z)
    for j,(x,y) in enumerate(centers):
        rad=np.hypot(xx-x,yy-y)
        keep=(rad>1.72)&(rad<2.58)
        assert keep.sum()>12,(k,z,j,keep.sum())
        angle=np.arctan2(yy[keep]-y,xx[keep]-x)
        u=rad[keep];data[j].append(np.angle(np.sum((u-u.mean())*np.exp(1j*angle))))
 results=[]
 for profile in data:
    coeff=np.polyfit(zs,np.unwrap(profile),1)
    results.append(2*math.pi/coeff[0])
 assert np.allclose(results,.70,atol=.009),results
 print(k,'G-code, right hand pitch',np.round(results,4),'mm, layers checked',len(zs),'per post',flush=True)
