"""Stereo cassette designed for Mona's original 3.5 inch lift-off monitor.
Local +Z points toward the user. All dimensions and placements are in mm.
Run using build123d 0.14 and trimesh. Supply a scratch folder as argv 1.
"""
from pathlib import Path
from build123d import *
from math import sqrt
import sys, os, json, trimesh, numpy as np
base=Path(__file__).resolve().parents[1]
parent=base.parents[1]
out=parent/'outputs/Mona 3.5-inch retro case/Mona - stereo CRT'
tmp=Path(sys.argv[1])
for folder in (tmp/'data',tmp/'render',tmp/'qa',out/'CAD',out/'Print',out/'Preview'):folder.mkdir(parents=True,exist_ok=True)
tall=base/'checks/tall-crt'
integrated=base/'checks/integrated-crt'
X=-9.5
mount=Pos(0,59,79)*Rot(X=82)*Pos(0,26,0)
stations=(X-28.5,X+28.5)
# Based on orthogonal views of 681842e72bc75683ff3329f4, rounded.
PX,PY=36.,90.
postOD, tapD = 7.2,3.40
rear=-89.8
plate=rear+2.8
front=plate+3.6
seat=front+10.
ear=2.0
lidZ=-54.6
fasteners=[(x,y) for x in (X-59,X+59) for y in (-30.5,30.5)]
pi_holes=[(x,y) for x in (-23.,35.) for y in (-24.5,24.5)]
centers=[(x,y) for x in stations for y in (-20.9,20.9)]
def holes(cx):return [(cx+u*PX/2,v*PY/2) for u in (-1,1) for v in (-1,1)]
def box(x0,x1,y0,y1,z0,z1):
    return Pos(x0,y0,z0)*Box(x1-x0,y1-y0,z1-z0,align=(Align.MIN,)*3)
def cy(x,y,z0,z1,r):
    return Pos(x,y,z0)*Cylinder(r,z1-z0,align=(Align.CENTER,Align.CENTER,Align.MIN))
def cone(x,y,z0,z1,r0,r1):
    return Pos(x,y,z0)*Cone(r0,r1,z1-z0,align=(Align.CENTER,Align.CENTER,Align.MIN))
def rr(x,y,z0,z1,w,h,r):
    return extrude(Pos(x,y,z0)*RectangleRounded(w,h,r), amount=z1-z0)
def profile(rows):
    return loft([Pos(X,-1.5,z)*RectangleRounded(w,h,r) for z,w,h,r in rows],ruled=True)
def slot(x,y,z0,z1,w,h,ang=0):
    return extrude(Pos(x,y,z0)*SlotOverall(w,h,rotation=ang),amount=z1-z0)
def post(x,y):
    # Tapered root stops before the grille clearance plane. The pilot is blind.
    shape=cy(x,y,plate-.24,seat,postOD/2)+cone(x,y,plate-.1,plate+1.95,5.65,postOD/2)
    return shape
def pilot(x,y):
    return cy(x,y,seat-12.2,seat+.2,tapD/2)+cone(x,y,seat-.56,seat+.05,tapD/2,2.31)
def make_back():
    # 128 x 111. Two continuous sloped transitions, square seating land.
    body=profile([(rear,124.,107.,9.),(rear+2,128.,111.,11.),(lidZ-1,128.,111.,11.),(lidZ,126.,109.,10.)])
    body-=rr(X,-1.5,plate,lidZ+1,121.6,104.6,7.8)
    for x,y in fasteners:
        body+=cy(x,y,plate-.25,lidZ,4.75)
    # Eight hidden M4 posts. The rear face is uninterrupted under each pilot.
    for cx in stations:
        for x,y in holes(cx):body+=post(x,y)
    voids=[]
    for x,y in fasteners:
        # Flat seat at -58, two single-layer bridge transitions under the small hole.
        voids.extend([cy(x,y,rear-1,-58,3.35),
            cy(x,y,-58.1,-57.8,3.35)&box(x-1.6,x+1.6,y-4,y+4,-58.2,-57.7),
            box(x-1.6,x+1.6,y-1.6,y+1.6,-57.9,-57.6),
            cy(x,y,-57.75,-53,1.55)])
    for x,y in centers:
        for i in range(-4,5):
            v=i*4.35
            voids.append(slot(x,y+v,rear-1,plate+.5,2*sqrt(20.0**2-v*v),2.68))
    for y in (-28,0,28):
        voids.append(slot(X,y,rear-1,plate+.5,21,3.15,90))
    for cx in stations:
        for x,y in holes(cx):voids.append(pilot(x,y))
    return body.cut(*voids).clean()
def make_carrier():
    # Preserve hole positions, reference plane and 3 mm spacer stack on the Pi.
    s=profile([(lidZ,126.,109.,10.),(-53.9,127.4,110.4,10.7),(-52,123.6,106.6,8.8)])
    for x,y in pi_holes:
        s+=cy(x,y,-52.15,-28.2,3.35)
        s-=cy(x,y,-37.2,-27.9,1.05)
    for x,y in fasteners:s-=cy(x,y,-56,-51,1.50)
    # Two 22 x 21 insulated adhesive lands, including room behind both modules.
    for sign in (-1,1):
        s+=rr(-51,sign*13.7,-52.2,-50.5,22,21,1.6)
        s-=rr(-33.55,sign*20,-56,-50,10.4,10,2.)
    for x in (-33,-25,-17,-9,-1,7,15,23,31):
        s-=slot(x,0,-56,-51,24,3.2,90)
    for y in (-42.,42.):
        for x in (X-30,X,X+30):
            s-=slot(x,y,-56,-51,21,2.8)
    return s
def make_gauge():
    # Narrow open centre leaves both cones free; posts are identical to the full print.
    frame=rr(0,0,rear,plate,46.8,100.8,5.)-rr(0,0,rear-1,plate+1,40,91.6,4.2)
    for x,y in holes(0):frame+=cy(x,y,rear,plate,5.4)
    for x,y in holes(0):
        frame+=post(x,y)
        frame-=pilot(x,y)
    return frame
def spk(cx, plain=False):
    # Reconstructed fit model. Body, recessed corner ears, rim and wire separately.
    s=rr(cx,0,front,front+21.1,45,100,3.0)
    for x,y in holes(cx):
        # Broad internal relief at each corner (open on both adjacent edges).
        sx=1 if x>cx else -1; sy=1 if y>0 else -1
        for a,b in ((front-1,seat),(seat+ear,front+22)):
            r=4.18
            recess=cy(x,y,a,b,r)
            recess+=box(min(x,x+sx*8),max(x,x+sx*8),y-r,y+r,a,b)
            recess+=box(x-r,x+r,min(y,y+sy*9),max(y,y+sy*9),a,b)
            recess+=box(min(x,x+sx*8),max(x,x+sx*8),min(y,y+sy*9),max(y,y+sy*9),a,b)
            s-=recess
        s-=cy(x,y,seat-.2,seat+ear+.2,3.05)
    if plain:return s
    for y in (-20.9,20.9):
        s-=cy(cx,y,front-1,front+2.2,17.75)
        s+=Pos(cx,y,front+1.3)*Torus(14.8,2.85)
        s+=cy(cx,y,front+.7,front+2.3,12.2)
        if y<0:s+=Pos(cx,y,front+7.45)*Sphere(8.6)
    return s
def m4(x,y):
    p=seat+ear
    return (cy(x,y,p-12,p,2)+cy(x,y,p,p+4.,3.5))-extrude(Pos(x,y,p+1.8)*RegularPolygon(1.75,6),amount=2.4)
def save(name,s,printable=None):
    assert s.is_valid and len(s.solids())==1,(name,len(s.solids()),s.is_valid)
    export_brep(s,tmp/'data'/(name+'.brep'))
    print(name,'volume',round(s.volume),'mm3',s.bounding_box().size,flush=True)
    if printable:
        bounds=s.bounding_box()
        oriented=Pos(-bounds.center().X,-bounds.center().Y,-bounds.min.Z)*s
        path=out/'Print'/(printable+'.stl')
        export_stl(oriented,path,tolerance=.025,angular_tolerance=.085)
        mesh=trimesh.load_mesh(path)
        assert mesh.is_volume and len(mesh.split(only_watertight=False))==1,name
        export_step(s,out/'CAD'/(printable+'.step'))
def build():
    save('sample',make_gauge(),'01 M4 fit test')
    save('back',make_back(),'02 Twin speaker back')
    save('carrier',make_carrier(),'03 Dual amp Pi carrier')
    s=spk(0)
    save('speaker',s)
    export_step(Pos(0,0,-front)*s,out/'CAD'/'Speaker - reconstructed fit model.step')
if __name__=='__main__':build()
