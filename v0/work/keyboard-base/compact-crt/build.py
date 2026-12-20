"""Side-firing stereo CRT. Fits the original keyboard, latch, outline and badge.
Local +Z points toward the user. All dimensions and placements are in mm.
Run using build123d 0.14 and trimesh. Supply a scratch folder as argv 1.
"""
from pathlib import Path
from build123d import *
from math import sqrt
import sys, os, json, trimesh, numpy as np
base=Path(__file__).resolve().parents[1]
parent=base.parents[1]
out=parent/'outputs/Mona 3.5-inch retro case/Mona - compact CRT'
tmp=Path(sys.argv[1])
for folder in (tmp/'data',tmp/'render',tmp/'qa',out/'CAD',out/'Print',out/'Preview'):folder.mkdir(parents=True,exist_ok=True)
tall=base/'checks/tall-crt'
integrated=base/'checks/integrated-crt'
X,Y=-9.5,6.
DX,DY,DZ=X+4.5,Y+.4,4.
shift=Pos(DX,DY,DZ)
SZ=-57.95
mount=Pos(0,59,79)*Rot(X=82)*Pos(0,26,0)
# Based on orthogonal views of 681842e72bc75683ff3329f4, rounded.
PX,PY=36.,90.
postOD, tapD = 7.2,3.40
rear=-89.8
plate=rear+2.8
front=plate+3.6
seat=front+10.
ear=2.0
fasteners=[(x,y) for x in (X-52,X+52) for y in (Y-35,Y+35)]
fasteners[0]=(-38.5,-29.5)  # Leave the full original harness channel open.
pi_holes=[(x+DX,y+DY) for x in (-23.,35.) for y in (-24.5,24.5)]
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
def neck(rows):
    return loft([Pos(0,y,0)*(Plane.XZ*Pos(x,z)*RectangleRounded(w,d,r))
                 for y,x,z,w,d,r in rows],ruled=True)
# One continuous housing including the front reveal and the original sliding foot.
# Coordinates in the monitor's local, tilted frame, in millimetres.
def side(sign, slide=0.):
    return Pos(X+sign*62.25,Y,SZ-slide)*Rot(Y=-sign*90)*Pos(0,0,-rear)
rearfix=[(x,y) for x in (X-24.5,X+24.5) for y in (-44.5,56.5)]
def lip(sign,u,v,sy,a,b,z0,z1):
    return box(*sorted((X+sign*u,X+sign*v)),*sorted((6+sy*a,6+sy*b)),z0,z1)
def flank(sign,y,z,w,d,r):
    return Pos(X+sign*50,0,0)*extrude(Plane.YZ*Pos(y,z)*RectangleRounded(w,d,r),amount=26,dir=(sign,0,0))
def make_panel():
    p=rr(X,Y,-85.5,-82.5,127.05,109.05,5.1)
    for x,y in rearfix:
        # The 2.7 mm counterbore recesses the head, preserving a 3 mm bearing land.
        p+=cy(x,y,-82.6,-79.8,4.25)
        p-=cy(x,y,-86,-82.8,2.88)
        p-=cy(x,y,-86,-79,1.55)
    return p
def ramp_y(x,sy,w,inner,z0,length):
    # Grow ledges from the case walls at <=45 degrees in the face-down slice.
    edge=6+sy*55.38
    return extrude(Pos(x-w/2,0,0)*(Plane.YZ*Polygon((6+sy*inner,z0),(edge,z0),(edge,z0+length),align=None)),amount=w,dir=(1,0,0))
def make_shell():
    rows=[(7.6,129.6,-49.4,61.4,7.3),(5.4,134,-51.6,63.6,9.5),(-84.8,134,-51.6,63.6,9.5),(-85.5,132.6,-50.9,62.9,8.8)]
    body=loft([Pos(X,(b+t)*.5,z)*RectangleRounded(w,t-b,r) for z,w,b,t,r in rows],ruled=True)
    foot=neck([(-35.8,-18,-22,98,31,3),(-34.6,-18,-22,101,34,3),
               (-27.0,-18,-22,101,34,3),(-18,-17,-21,106,39,3.5),(-10,-15,-21,111,40,4)])
    foot-=box(-30,36,-31.76,-27.84,-24.85,-19.15)
    # A shallow pocket receives the spring bump only once the pin is fully inserted.
    foot-=box(23.5,28.6,-31.8,-27.8,-19.25,-18.4)
    for xmin,xmax in [(-42.,-31.),(-13.,7.)]:
        foot-=box(xmin,xmax,-36.2,-8.5,-37,-26)
        foot-=box(xmin,xmax,-36.2,-8.5,-18,-7)
    body+=Pos(0,-26,0)*foot
    for x in (-23.,19.):
        body-=Pos(0,-26,0)*neck([(-36.,x,-22,8.35,14.75,1.5),(-35.,x,-22,8.,14.4,1.5),(-22.85,x,-22,8.,14.4,1.5)])
    body-=rr(X,Y,-87.,1.2,128.,110.,5.5)
    body-=box(-64.5,-45.5,-99,0,-26,-12)
    # Same optical and physical centre for the Pi, glass, pink ring and aperture.
    body-=rr(X,Y,.45,4.05,89,60,2.5)
    body-=loft([Pos(X,Y,z)*RectangleRounded(w,h,r) for z,w,h,r in
                [(4,91.9,63,4),(5.3,91.9,63,4),(7.75,97.9,69,6.2)]],ruled=True)
    # Narrow input grille, deliberately outside the display stack.
    cuts=[slot(X+dx,Y,.4,8.2,l,1.72,90) for dx,l in [(-60,11),(-56.4,17),(-52.8,12)]]
    cuts+=[slot(-32,y,6.7,8.2,51.,1.28) for y in (-37.,-40.)]
    cuts+=[cy(x,-38.5,5.48,8.8,1.06) for x in (23,37)]
    for y,w,d,z in [(-19,17,24,-16),(-1.1,16.4,24,-16),(17.8,19,27,-16.5)]:
        cuts.append(flank(-1,y+DY,z+DZ,w,d,1.9))
    cuts.append(flank(1,DY,-26.5+DZ,31,17,3.2))
    cuts.append(Pos(DX,30.5+DY,DZ)*extrude(Plane.XZ*Pos(12.9,-21.4)*RectangleRounded(47.6,16.8,2.2),amount=50,dir=(0,1,0)))
    for i in range(-7,8):
        cuts.append(Pos(0,36,0)*extrude(Plane.XZ*Pos(X+i*5.65,-40.5)*SlotOverall(24,2.8,rotation=90),amount=43,dir=(0,1,0)))
    for sign in (-1,1):
        for cy0 in (-20.9,20.9):
            for k in range(-4,5):
                h=k*4.35
                length=2*sqrt(19.55**2-h*h)
                cuts.append(Pos(X+sign*54,0,0)*extrude(Plane.YZ*Pos(Y+cy0+h,SZ)*SlotOverall(length,2.72,rotation=90),amount=19,dir=(sign,0,0)))
    body=body.cut(*cuts).clean()
    for sign in (-1,1):
        for sy in (-1,1):
            body+=ramp_y(X+sign*59.55,sy,7.3,48.25,-29.4,8.0)
            body+=lip(sign,55.9,64.35,sy,48.4,54.1,-33.45,-29.3)
            body+=lip(sign,56,59.,sy,51.05,55.4,-82.45,-33.3)
            body+=lip(sign,57.95,62.95,sy,53.2,55.4,-82.45,-33.3)
            body+=lip(sign,62.67,64.3,sy,47,54.1,-82.45,-33.3)
    for x,y in fasteners:
        if (x,y)==fasteners[0]:
            body+=cy(x,y,-28.3,1.45,4.35)
            body-=cy(x,y,-29,-17.6,1.05)
            continue
        a=1 if x>X else -1
        body+=box(*sorted((x,x+a*12.55)),y-4.,y+4.,-28.3,-15.9)
        body+=cy(x,y,-28.3,-15.9,4.5)
        edge=X+a*64.4
        body+=extrude(Pos(0,y-4.5,0)*(Plane.XZ*Polygon((x-a*4.62,-16.),(edge,-16.),(edge,1.62),align=None)),amount=9,dir=(0,1,0))
        body-=cy(x,y,-29,-17.6,1.05)
    for x,y in rearfix:
        sy=1 if y>Y else -1
        body+=box(x-4.65,x+4.65,*sorted((y,y+sy*5.2)),-79.8,-66.2)
        body+=cy(x,y,-79.8,-66.2,4.95)
        body+=ramp_y(x,sy,9.9,45.4,-66.3,11.2)
        body-=cy(x,y,-80.2,-69.1,1.05)
    return body.clean()
def make_carrier():
    # The rear side is flat for printing and has two insulating tape areas.
    s=rr(X,Y,-30.7,-28.3,114,81,5.0)
    for x,y in pi_holes:
        s+=cy(x,y,-28.45,-24.2,3.65)
        s-=cy(x,y,-29.3,-23.9,1.05)
    for x,y in fasteners:s-=cy(x,y,-31.5,-27.5,1.50)
    for x in (X-27.5,X+27.5):
        for sy in (-1,1):
            s-=rr(x,Y+sy*17.5,-32,-28,10.,7.,2.)
    for x in (X-8,X-2.67,X+2.67,X+8):
        s-=slot(x,Y,-32,-28,37,2.8,90)
    for sy in (-1,1):
        for x in (X-14,X,X+14):
            s-=slot(x,Y+sy*31.5,-32,-28,11.,3.2)
    return s
def make_frame():
    # Narrow open centre leaves both cones free; posts are identical to the full print.
    frame=rr(0,0,rear,plate,48,105.6,1.3)-rr(0,0,rear-1,plate+1,40,91.6,4.2)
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
def save(name,s,printable=None,rot=Rot()):
    assert s.is_valid and len(s.solids())==1,(name,len(s.solids()),s.is_valid)
    export_brep(s,tmp/'data'/(name+'.brep'))
    print(name,'volume',round(s.volume),'mm3',s.bounding_box().size,flush=True)
    if printable:
        original=s
        s=rot*s
        bounds=s.bounding_box()
        oriented=Pos(-bounds.center().X,-bounds.center().Y,-bounds.min.Z)*s
        path=out/'Print'/(printable+'.stl')
        export_stl(oriented,path,tolerance=.025,angular_tolerance=.085)
        mesh=trimesh.load_mesh(path)
        assert mesh.is_volume and len(mesh.split(only_watertight=False))==1,name
        export_step(original,out/'CAD'/(printable+'.step'))
def build():
    parts=sys.argv[2:] or ['frame','carrier','panel','speaker','body']
    if 'frame' in parts:save('frame',make_frame(),'01 M4 side frame - print two')
    if 'carrier' in parts:save('carrier',make_carrier(),'03 Dual amp Pi carrier')
    if 'panel' in parts:save('panel',make_panel(),'04 Flush rear panel')
    if 'speaker' in parts:
        s=spk(0)
        save('speaker',s)
        export_step(Pos(0,0,-front)*s,out/'CAD'/'Speaker - reconstructed fit model.step')
    if 'body' in parts:save('body',make_shell(),'02 One-piece CRT shell',Rot(X=180))
if __name__=='__main__':build()
