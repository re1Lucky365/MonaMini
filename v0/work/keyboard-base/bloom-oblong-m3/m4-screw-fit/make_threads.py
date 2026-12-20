"""Print-fit options for the existing Mona side rails. Millimetres, positive Z up.
Run using build123d 0.14 with numpy and trimesh. Parts have a flat Z=0 bed face.
"""
from build123d import *
from math import sqrt, pi
from pathlib import Path
import json,sys,os,time
import numpy as np
import trimesh
dest=Path(sys.argv[1]).resolve()
scratch=Path(sys.argv[2]).resolve()
for p in [dest,scratch]: p.mkdir(exist_ok=True,parents=True)
pitch=0.70
major=2.0
minor=major-5*sqrt(3)*pitch/16
journal={'A':.10,'B':.16,'C':.22}
# Dimensions taken directly from the body/ear datums of Mona M3, in print pose.
bed=0.
plate=2.8
seat=16.4
depth=12.2
post_radius=3.6
xy=[(x,y) for x in (-18.,18.) for y in (-45.,45.)]
def cy(x,y,a,b,r):
    return Pos(x,y,a)*Cylinder(r,b-a,align=(Align.CENTER,Align.CENTER,Align.MIN))
def cn(a,b,r,R):
    return Pos(0,0,a)*Cone(r,R,b-a,align=(Align.CENTER,Align.CENTER,Align.MIN))
def rr(x,y,z,h,w,d,r):
    return extrude(Pos(x,y,z)*RectangleRounded(w,d,r), amount=h)
def thread_tool(key):
    offset=journal[key]
    core=minor+offset
    # Truncated 60 degree groove. Right-hand helix advances one pitch counterclockwise as seen from +Z.
    root=major+offset
    r0=core-.045
    h=pitch/16
    b=h+(root-r0)/sqrt(3)
    bottom=seat-depth
    start=bottom+.32
    path=Helix(pitch,18*pitch,root,center=(0,0,start))
    section=Plane.XZ*Polygon((r0,start-b),(root,start-h),(root,start+h),(r0,start+b),align=None)
    swept=sweep(section,path=path,is_frenet=True)
    inner=cy(0,0,bottom,seat+1.44,core)
    # Flare at the entrance. Preserve the 12.2 mm blind depth and more than 10 mm of usable thread.
    lead=cn(seat-.80,seat+.08,core-.05,2.63)
    cutter=inner.fuse(swept,lead)
    assert cutter.is_valid and len(cutter.solids())==1
    return cutter
def post(key):
    blank=cy(0,0,plate-.24,seat,post_radius)+cn(plate-.10,plate+1.95,5.65,post_radius)
    part=blank-thread_tool(key)
    assert part.is_valid and len(part.solids())==1
    return part
def frame(key,stud):
    s=rr(0,0,bed,plate,48,105.6,1.3)-rr(0,0,-1,plate+2,40,91.6,4.2)
    for x,y in xy:s+=cy(x,y,0,plate,5.4)
    s=s.fuse(*[Pos(x,y,0)*stud for x,y in xy]).clean()
    return s
def sample(studs):
    s=rr(0,0,0,plate,46,18,2.5)
    for i,k in enumerate(journal):
        x=15*(i-1)
        s+=Pos(x,2.3,0)*studs[k]
        # The marks are recessed, so the coupon has the same heights and layer count as the frames.
        for j in range(i+1):
            s-=cy(x+2.55*(j-i/2),-6.1,plate-.7,plate+.1,.84)
    return s.clean()
def short_test():
    # Same last 4.08 mm of each post, translated by a multiple of 0.08 so layers match.
    # The screw passes freely out of the bottom. Give the first printed layers a little relief.
    h=4.08
    shift=seat-h
    s=rr(0,0,0,1.32,39,14,2.2)
    for i,k in enumerate(journal):
        x=12*(i-1)
        s+=cy(x,1.5,0,h,post_radius)
        s-=Pos(x,1.5,-shift)*thread_tool(k)
        s-=Pos(x,1.5,0)*cn(-.05,.57,2.50,1.70)
        for j in range(i+1):
            s-=cy(x+2.5*(j-i/2),-4.35,.67,1.55,.83)
    return s.clean()
def save(obj,name,post_count):
    assert obj.is_valid and len(obj.solids())==1
    print(name,'solid',round(obj.volume,2),flush=True)
    export_brep(obj,scratch/(name+'.brep'))
    export_stl(obj,dest/(name+'.stl'),tolerance=.009,angular_tolerance=.10)
    mesh=trimesh.load_mesh(dest/(name+'.stl'))
    print(name,mesh.extents,len(mesh.faces),mesh.is_volume,flush=True)
    assert mesh.is_volume and mesh.body_count==1 and abs(mesh.volume/obj.volume-1)<.003
    assert abs(mesh.bounds[0,2])<.003 and abs(mesh.extents[2]-(4.08 if 'quick' in name else seat))<.003
    export_step(obj,dest/(name+'.step'))
    print('saved',name,flush=True)
def onepost(key):
    f=scratch/(key+'.brep')
    if f.exists():return import_brep(f)
    ob=post(key);export_brep(ob,f);print('post',key,round(ob.volume,2),flush=True)
    return ob
if __name__=='__main__':
    for k in (sys.argv[3:] or ['B','A','C','sample']):
        if k=='quick':save(short_test(),'M4 quick check',3)
        elif k=='sample':
            save(sample({k:onepost(k) for k in journal}),'00 M4 fit test',3)
        else:save(frame(k,onepost(k)),'M4 speaker frame '+k,4)
