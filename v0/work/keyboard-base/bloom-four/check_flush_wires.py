"""Blender check of sampled wire paths against exported solids in the monitor frame.
Run check_screen_and_cover.py with --flush --reference or --inset --reference.
Blender -b --python-exit-code 1 -P check_flush_wires.py -- [--inset] export-directory.
Driver pigtails are illustrative up to the free space below each speaker.
"""
import sys
import math,struct
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
folder=Path(sys.argv[-1]).resolve()
def load(path,off=(0,0,0),flip=False,mat=None):
    v=[];f=[]
    for t in struct.iter_unpack('<12fH',path.read_bytes()[84:]):
        n=len(v)
        for x,y,z in zip(*[iter(t[3:12])]*3):
            v.append((off[0]+(-x if flip else x),y+off[1],off[2]+(-z if flip else z)))
        f.append((n,n+1,n+2))
    if mat: v=[mat@Vector(pt) for pt in v]
    return BVHTree.FromPolygons(v,f,all_triangles=True)
def part(id):return next((folder/'Print').glob(id+' *.stl'))
inset='--inset' in sys.argv
if inset:
    back=next((Path(__file__).resolve().parents[3]/'outputs/Mona - Current/Outside up').glob('01*.stl'))
meshes={'shell':load(part('07' if inset else '04'),(-9.5,-2.217459,-84.60)),
        'plate':load(part('01'),(-8.17,8.82,-30.7)),
        'lid':load(back if inset else part('05'),(-9.5,6.0 if inset else 4.65,-73.3),True),
        'L':load(folder/'Driver-1.stl'),'R':load(folder/'Driver1.stl')}
def arc(p,f,g,r,a=math.pi/2):
    for j in range(1,321):
        t=j*a/320
        yield p+Vector(f)*(r*math.sin(t))+Vector(g)*(r*(1.-math.cos(t)))
def line(a,b):
    return [a.lerp(Vector(b),t/500) for t in range(1,501)]
# 4.8 mm jacket, 10.5 mm centreline bend at the plug. Come back inboard
# above the carrier, then turn toward the bottom slot before the cover.
def power(r=10.5,height=12.2):
    a=[Vector((-26.32,45.12,-17.4))]
    u=height/(2*r)
    a.extend(arc(a[-1],(-1,0,0),(0,u,-math.sqrt(1-u*u)),r,math.pi))
    a.extend(arc(a[-1],(1,0,0),(0,0,-1),14.))
    a.extend(arc(a[-1],(0,0,-1),(0,-1,0),69.+a[-1].z))
    a.extend(line(a[-1],(-12.32,-14.,-69.)))
    b=math.acos(1.-(29.35-12.32)/36.)
    a.extend(arc(a[-1],(0,-1,0),(-1,0,0),18.,b))
    a.extend(arc(a[-1],(-math.sin(b),-math.cos(b),0),(math.cos(b),-math.sin(b),0),18.,b))
    a.extend(line(a[-1],(-29.35,-50.,-69.)))
    a.extend(arc(a[-1],(0,-1,0),(0,0,-1),12.))
    a.extend(line(a[-1],(-29.35,-62.,-102.)))
    return a
def wires():
    routes=[
    [(-56.,-84.,-23.),(-56.,-49.,-19.),(-56.,-37.7,-19.),(-50.,-37.7,-29.),(-39.,-37.7,-29.),(-34.,-37.7,-29.),(-31.,-41.,-38.),(-31.,-46.9,-43.),(-40.,-47.,-48.),(-40.,-47.,-67.)],
    [(-50.8,-84.,-23.),(-50.8,-54.,-19.),(-50.8,-43.,-19.),(-45.,-43.,-29.),(-35.,-43.,-29.),(7.,-43.,-29.),(14.,-43.,-29.),(14.,-43.,-38.),(14.,-46.9,-43.),(22.,-47.,-49.),(22.,-47.,-67.)]]
    result=[]
    for j,pts in enumerate(routes):
        a=[Vector(pts[0])]
        for index in ((1,4,7,9),(1,4,5,8,10))[j]:
            start=0 if len(a)==1 else last
            for t in range(1,401):
                v=list(map(Vector,pts[start:index+1]))
                while len(v)>1:v=[u.lerp(w,t/400) for u,w in zip(v,v[1:])]
                a.append(v[0])
            last=index
        result.append(a)
    return result
def check(msg,a,r):
    gaps={}
    for name,m in meshes.items():
        d,p=min(((m.find_nearest(p)[3],p) for p in a),key=lambda v:v[0])
        gaps[name]=round(d-r,3)
        if d-r<.05:print(name,'tight at',p,m.find_nearest(p)[0])
    print(msg,gaps,flush=True)
    return min(gaps.values())

def tr(x,y,z):return Matrix.Translation((x,y,z))
def rot(ax,angle):return Matrix.Rotation(math.radians(angle),4,ax)
pose=tr(0,59,79)@rot('X',82)@tr(0,26,0)@tr(0,-51.2,-22)@rot('X',-14)@tr(0,56,22)
root=Path(__file__).resolve().parents[1]
meshes['lock']=load(root/'checks/tall-crt/render/lock.stl',mat=pose.inverted())
meshes['keyboard']=load(root/'checks/integrated-crt/keyboard-assembled.stl',mat=pose.inverted())
for j,w in enumerate(wires()):
    assert check('lead '+str(j),w,1.8)>1.0
assert check('power',power(),2.4)>.4
from mathutils.kdtree import KDTree
a,b=wires()
for u,v,r in [(a,b,3.6),(power(),a,4.2),(power(),b,4.2)]:
 k=KDTree(len(u))
 for i,p in enumerate(u):k.insert(p,i)
 k.balance()
 gap=min(k.find(p)[2] for p in v)-r
 print('Cable gap',round(gap,3))
 assert gap>1.
