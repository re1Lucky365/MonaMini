"""Side-firing stereo CRT. Continuous 6.4 mm posts with integral spacer height.
Local +Z points toward the user. All dimensions and placements are in mm.
Run using build123d 0.14 and trimesh. Supply a scratch folder as argv 1.
"""
from pathlib import Path
from build123d import *
from math import sqrt
import sys, os, json, trimesh, numpy as np
base=Path(__file__).resolve().parents[1]
parent=base.parents[1]
out=parent/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four'
tmp=Path(sys.argv[1])
for folder in (tmp/'data',tmp/'render',tmp/'qa',out/'CAD',out/'Print',out/'Preview'):folder.mkdir(parents=True,exist_ok=True)
tall=base/'checks/tall-crt'
integrated=base/'checks/integrated-crt'
X,Y=-9.5,6.
DX,DY,DZ=X+4.5,Y+.4,4.
# Offset measured on the lit LCD in the assembled unit, relative to the old throat.
# Reserve 6.2 mm extra below the square-edged screen stack for the badge.
RAISE=3.10
# Shift the board and four mounting bosses by the measured active-area offset.
LCD_DX,LCD_DY=-1.67,RAISE+.72
MX,MY=-2.25+LCD_DX,-1.0+LCD_DY
delta=Pos(MX,MY,0)
shift=delta*Pos(DX,DY,DZ)
aperture=(71.30,47.50,1.75)
SZ=-57.05
SY=Y-1.75
SHELL_BACK=-84.60
LID_Z=-80.05
X_FACE=46.70
# The lock and keyboard stay in their old frame. The shell pivots above them.
dock=Pos(0,59,79)*Rot(X=82)*Pos(0,26,0)
tilt, lift = 22., 4.8
tilt_pose=Pos(0,lift-56,-22)*Rot(X=8-tilt)*Pos(0,56,22)
shoe=tilt_pose.inverse()
mount=dock*tilt_pose
# Based on orthogonal views of 681842e72bc75683ff3329f4, rounded.
PX,PY=36.,90.
postOD, tapD = 7.2,3.40
rear=-89.8
plate=rear+2.8
front=plate+3.6
seat=front+10.
ear=2.0
fasteners=[(x,y) for x in (X-46,X+46) for y in (Y-35,Y+35)]
fasteners[0]=(-38.5,-29.5)  # Leave the full original harness channel open.
# Inboard by 10 mm to free the whole USB-A edge. Retain the other three holes.
fasteners[1]=(-45.5,41.)
fasteners=[(x+MX,y+MY) for x,y in fasteners]
pi_holes=[(x+DX+MX,y+DY+MY) for x in (-23.,35.) for y in (-24.5,24.5)]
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
    return Pos(X+sign*X_FACE,SY,SZ-slide)*Rot(Y=-sign*90)*Pos(0,0,-front)
rearfix=[(X+dx,Y+sy*45.6) for sy in (-1,1) for dx in (-51.0,51.0)]
mount_bore=3.00
def rail(n,a,b,lo,hi,z0,z1):
    return box(*sorted((X+n*a,X+n*b)),Y+lo,Y+hi,z0,z1)

def make_panel():
    from vents import pattern,selected
    # Stops against the four corner lands. Rear edge of each speaker has a 0.5 mm running fit.
    p=skin([(-83.55,109.7,108.50,7.15),(-83.25,110.3,109.1,7.45),(LID_Z,110.3,109.1,7.45)])
    for x,y in rearfix:
        p-=cy(x,y,-85.0,-81.55,3.15)
        p-=cy(x,y,-85.0,-79.0,mount_bore/2)
    vents=[]
    for u,v,length,width,ang in pattern(selected):
        vents.append(cy(X+u,Y+v,-85.0,-79.0,width/2) if length==width else slot(X+u,Y+v,-85.0,-79.0,length,width,ang))
    opening=cy(X-13,Y-49,-85.0,-79.0,3.2)+box(X-15.8,X-10.2,Y-56,Y-49,-85.0,-79.0)
    p=p.cut(*vents,opening)
    # Capture the inner lower edge after the leads are in place. These
    # short tongues leave the whole floor clear while loading the speaker.
    for n in (-1,1):
        p+=loft([Pos(X+n*k,Y-24,z)*RectangleRounded(w,h,.7)
                 for z,k,w,h in ((-80.2,23.35,3.6,21.),(-74.5,23.35,3.6,21.),(-73.3,23.,2.1,18.))],ruled=True)
    return p.clean()
def ramp_y(x,sy,w,inner,z0,length):
    # Grow ledges from the case walls at <=45 degrees in the face-down slice.
    edge=6+sy*55.38
    return extrude(Pos(x-w/2,0,0)*(Plane.YZ*Polygon((6+sy*inner,z0),(edge,z0),(edge,z0+length),align=None)),amount=w,dir=(1,0,0))
def skin(rows):
    return loft([Pos(X,Y,z)*RectangleRounded(w,h,r) for z,w,h,r in rows],ruled=True)
# Six-petal orange inlay. The cream of the front shows through the centre.
BX,BY=X,Y-44.45
def bloom_face(clearance):
    from math import sin,cos,pi
    sk=Pos(BX,BY)*Circle(3.95+clearance)
    for j in range(6):
        a=j*pi/3
        sk+=Pos(BX+3.79*cos(a),BY+3.79*sin(a))*Circle(2.53+clearance)
    return sk
def make_badge():
    s=extrude(Pos(0,0,6.42)*bloom_face(0),amount=2.48)-cy(BX,BY,6,9.6,1.64)
    return fillet(s.faces().sort_by(Axis.Z)[-1].edges(),.38)-cy(BX,BY,6,9.6,1.84)
# The 17 round-ended slits trace one continuous stadium, with both
# endcap centres coincident with the acoustic centres (41.8 mm apart).
PITCH, SLIT, WIDE, HALF_SPAN = 4.65, 2.85, 39., 20.90
top_centers=tuple(5.65*i for i in range(-7,8))
def slot_length(k):
    r=(WIDE-SLIT)/2
    h=max(0.,abs(k)*PITCH-HALF_SPAN)
    return SLIT+2*sqrt(r*r-h*h)
def cable(radius):
    import math
    start=Vector(-23.4+MX,42.3+MY,-17.4)
    r=16.6+MX
    q=14.
    a=math.atan2(q,r)+math.asin((14.90-MY-q)/math.hypot(q,r))
    u=Vector(0,math.sin(a),-math.cos(a))
    def first(t):return start+Vector(-r*math.sin(t),0,0)+u*(r*(1-math.cos(t)))
    join=first(math.pi/2)
    def sec(t):return join+Vector(0,q*(math.cos(a-t)-math.cos(a)),-q*(math.sin(a)-math.sin(a-t)))
    end=sec(a)
    arc1=Edge.make_three_point_arc(start,first(math.pi/4),join)
    arc2=Edge.make_three_point_arc(join,sec(a/2),end)
    # Cross the central bay, avoiding the cones, lead strain reliefs and fasteners.
    edges=[arc1,arc2]
    def turn(point,tangent,new_dir,radius):
        u,v=Vector(tangent),Vector(new_dir)
        mid=point+u*(radius/math.sqrt(2))+v*(radius*(1-1/math.sqrt(2)))
        final=point+(u+v)*radius
        edges.append(Edge.make_three_point_arc(point,mid,final))
        return final
    h=turn(end,(0,0,-1),(1,0,0),17.5)
    j=turn(h,(1,0,0),(0,-1,0),17.5)
    k=Vector(-5.,-33.50,j.Z)
    edges.append(Edge.make_line(j,k))
    b=turn(k,(0,-1,0),(-1,0,0),9.5)
    c=turn(b,(-1,0,0),(0,0,-1),8.)
    edges.append(Edge.make_line(c,(-22.5,-43.,-116.)))
    path=Wire(edges)
    return sweep(Plane(origin=start,z_dir=(-1,0,0))*Circle(radius),path=path)

def finish_route(body):
    # Keep the entire ceiling flat. The only relief is near the bottom exit.
    lower=cable(2.9).intersect(box(-65.,15.,-60.,-24.,-120.,-25.))
    return body.cut(*lower.solids()).clean()

def column(x,y):
    land=cy(x,y,-28.3,-1.9,4.2)+cone(x,y,-1.9,1.55,4.2,4.92)
    # End the blind pilot in a self-supporting drill point, keeping the
    # 10.7 mm parallel portion and the original screw seat unchanged.
    return land-(cy(x,y,-29,-17.6,mount_bore/2)+cone(x,y,-17.6,-15.8,1.5,0.12))

# All contours refer to one centre. Preserve the full-size Classic silhouette.
FACE_W,FACE_H=124.8,107.2
MARGIN=14.05
WINDOW_X,WINDOW_Y=X,Y+RAISE
BEZ_W=round(FACE_W-2*MARGIN,2)
RIM=round((BEZ_W-aperture[0])/2,2)
BEZ_H=aperture[1]+2*RIM
BEZ_R,GAP=aperture[2]+RIM,.34

def make_trim():
    def border(z,offset):
        return Pos(WINDOW_X,WINDOW_Y,z)*RectangleRounded(BEZ_W+2*offset,BEZ_H+2*offset,BEZ_R+offset)
    rim=loft([border(z,offset) for z,offset in (
             (4.,-.45),(4.45,0.),(8.20,0.),(8.74,-.54),
             (9.03,-.93),(9.25,-1.45),(9.32,-2.05))],ruled=True)
    # Equal radial offsets at every height keep the rollover and window concentric.
    w,h,r=aperture
    view=loft([Pos(WINDOW_X,WINDOW_Y,z)*RectangleRounded(w+2*d,h+2*d,r+d)
               for z,d in ((3.80,0),(4.70,0),(5.16,.38),(5.8,1.38),(7.9,6.12),
                           (8.42,7.21),(8.96,8.24),(9.23,8.95),(9.45,9.55))],ruled=True)
    up=extrude(Pos(WINDOW_X,WINDOW_Y+30.5,3.85)*Polygon((-2.3,-1.5),(2.3,-1.5),(0,2.1),align=None),amount=.8)
    return (rim-view-up).clean()

def make_shell():
    # Restore the original full-size Bloom face, soft rollover and shoulder.
    # Keep the original side profile through Z=-68. Continue the sides to the
    # inset back without the old bump for the framed speaker fasteners.
    body=skin([(7.6,124.8,107.2,15.3),(5.15,130.4,112.8,18.1),
               (2.7,134.55,116.95,20.175),(.6,136.4,118.8,21.1),
               (-1.1,136.8,119.2,21.3),(-5.,136.8,119.2,21.3),
               (-10.,136.2,117.2,19.9),(-14.8,135.1,115.2,18.15),
               (-32.8,125.8,115.2,14.5),(-61.,115.8,115.2,10.15),
               (-68.,115.2,115.2,9.5),(-84.2,115.2,115.2,9.5),
               (SHELL_BACK,114.4,114.4,9.1)])
    # Transform only the connector. Cut the lock and peg pockets AFTER joining
    # the two solids so no part of the low rear shell closes off a press fit.
    foot=neck([(-35.8,-18,-22,98,31,3),(-34.6,-18,-22,101,34,3),
               (-27.0,-18,-22,101,34,3),(-18,-17,-21,106,39,3.5),(-9,-15,-21,111,40,4)])
    to_face=shoe*Pos(0,-26,0)
    body+=to_face*foot

    # Rounded undertray hides a recessed, rear-open path below the speaker leads.
    belly=extrude(Pos(X-46.5,0,0)*(Plane.YZ*Polygon(
        (-46.,-84.60),(-54.65,-84.60),(-55.25,-83.5),(-55.25,-33.),(-51.25,-28.5),(-46.,-28.5),
        align=None)),amount=93,dir=(1,0,0))
    # Internal gusset under the first shallow edge of the tilted shoe.
    # The exposed foot bearing and entry slot remain untouched.
    ramp=extrude(Pos(-49.95,0,0)*(Plane.YZ*Polygon(
        (-54.7,-42.65),(-58.3,-38.55),(-54.7,-37.1),align=None)),
        amount=80.90,dir=(1,0,0))
    body+=belly
    body+=ramp
    body-=to_face*box(-30,46,-31.76,-27.84,-24.85,-19.15)
    body-=to_face*box(23.5,28.6,-31.8,-27.8,-19.25,-18.4)
    # Tent the *hidden* roof of the cross-pin slot. Its unequal slopes
    # compensate for the socket's 14 degree rotation in print coordinates.
    # Apex toward the front (+Z) for open-back-down prints. The old
    # opposite apex is unnecessary. Keep the original rectangular fit.
    peak=extrude(Pos(-30,0,0)*(Plane.YZ*Polygon(
        (-31.76,-19.30),(-29.02,-16.20),(-27.84,-19.30),align=None)),
        amount=76,dir=(1,0,0))
    body-=to_face*peak
    # Leave a solid web between the two lanes and the keyboard tab seats.
    # Roof peaks across the 8 mm width avoid internal sacrificial supports.
    for x in (-23.,19.):
        socket=neck([(-36.,x,-22,8.35,14.75,1.5),(-35.,x,-22,8.,14.4,1.5),(-22.85,x,-22,8.,14.4,1.5)])
        roof=extrude(Pos(0,-36.1,0)*(Plane.XZ*Polygon(
            (x-4.,-16.3),(x,-11.30),(x+4.,-16.3),align=None)),
            amount=13.25,dir=(0,1,0))
        body-=to_face*socket.fuse(roof)

    # Room for the original LCD stack. The integral speaker guides meet
    # the inside walls at the crown and have continuous outside support.
    body-=skin([(1.2,130.,112.,18.3),(-6.,130.,112.,17.8),(-14.8,129.2,109.2,15.1),
                (-30.6,120.7,108.5,12.1),(-32.8,119.5,108.5,11.6),
                (-61.,109.6,108.6,7.1),(-68.,109.2,108.6,7.1),
                # Ease the inner lip above the back rebate. The uninterrupted
                # centre section no longer has a screw post to break the span.
                (-79.15,109.2,108.6,7.1),(-80.05,109.2,109.84,7.1),
                (-85.4,109.2,109.84,7.1)])
    body-=rr(X,Y,-85.5,LID_Z,111.1,109.9,7.85)
    body-=box(-64.5,-45.5,-99,0,-26,-12)
    body-=shoe*box(-64.5,-45.5,-88,-42,-26,-12)
    for n in (-1,1):
        # Clear to the rear with no ledge where a wire can get caught.
        body-=rail(n,12.,44.,-58.65,-45.,-86.,-31.05)
    # Central mounting shelf for a separately printed surround. Retain flat glass clearance.
    # Keep the glass pocket at full width. Above it, broaden the contact
    # land so both narrower pink legs have solid support when seated.
    body-=rr(X+MX,Y+MY,.45,3.30,89,60,2.5)
    # Flush the right-hand shoulder with the glass pocket. A 0.48 mm step
    # here previously made the slicer span 55 mm on a single unsupported line.
    body-=rr(WINDOW_X,Y+MY,3.15,4.05,89+2*MX,60,2.5)
    body-=rr(WINDOW_X,WINDOW_Y,4.,10.,BEZ_W+2*GAP,BEZ_H+2*GAP,BEZ_R+GAP)
    cuts=[extrude(Pos(0,0,6.4)*bloom_face(.24),amount=2.)-cy(BX,BY,6.,9.,1.48)]
    for sign in (-1,1):
        for v,l in [(1.9,30),(-1.9,23)]:
            cuts.append(slot(X+sign*(10.2+l/2),BY+v,-.25,8.4,l,1.65))
    # Both side walls are uninterrupted except for the oblong speaker grilles.
    # Restore the roof over the unused ports. Keep the cooling slots.
    # Lower exit below the speaker. No roof relief.
    # Restore the continuous 15-slot row with matching depth to the side grilles.
    for distance in top_centers:
        cuts.append(Pos(0,36,0)*extrude(Plane.XZ*Pos(X+distance,SZ)*SlotOverall(WIDE,2.8,rotation=90),amount=43,dir=(0,1,0)))
    for sign in (-1,1):
        for k in range(-8,9):
            slot_face=Plane.YZ*Pos(SY+k*PITCH,SZ)*SlotOverall(slot_length(k),SLIT,rotation=90)
            cuts.append(Pos(X+sign*43,0,0)*extrude(slot_face,amount=32,dir=(sign,0,0)))

    body=body.cut(*cuts).clean()
    for n in (-1,1):
        # C-section at the top, and a narrow runner along the rigid outside
        # edge at the bottom. Nothing crosses the open lower wire passage.
        body+=rail(n,41.15,51.,48.7,55.,LID_Z,-30.6)
        body+=rail(n,44.05,50.,-55.,-52.20,LID_Z,-30.6)
        body+=rail(n,47.15,55.6,41.2,49.0,LID_Z,-65.7)
        body+=rail(n,47.15,55.6,45.65,49.0,-65.7,-30.6)
        body+=rail(n,47.15,55.6,-52.6,-43.0,LID_Z,-32.94)
        # Preserve the curved USB-C path around the left speaker.
        edge=-61.0 if n<0 else -54.0
        # Align each guide root with a 2.85 mm web between slots 4 and 5.
        body+=rail(n,24.10,26.75,48.70,54.9,LID_Z,edge)
        body+=rail(n,22.45,25.15,42.9,48.45,LID_Z,edge)
        body+=rail(n,24.10,25.15,47.,51.,LID_Z,edge)
        # Front stops contact the flat box, leaving the membranes untouched.
        body+=rail(n,38.25,47.5,45.65,53.6,-34.55,-29.10)
        body+=rail(n,36.7,47.5,-51.65,-44.,-34.55,-32.94)
    for x,y in fasteners:
        body+=column(x,y)
    for x,y in rearfix:
        body-=(cy(x,y,-81.,-68.,mount_bore/2)+cone(x,y,-68.,-66.2,1.5,0.12))
    from wire_slot import cut
    body=body.cut(cut(),box(-37.05,-21.65,-63,-43,-86.,LID_Z+.01)).clean()
    return fair_entry(finish_route(body))
def fair_entry(body):
    # The tilted keyboard edge used to project at 14 degrees over a narrow
    # part of the wire entry. Relieve it at ~45 degrees in print coordinates.
    # Only the inside corner beside the cable opening changes.
    bevel=extrude(Pos(0,-75,0)*(Plane.XZ*Polygon(
        (-64.5,-24.5),(-64.5,-32.94),(-53.45,-39.85),(-53.45,-24.5),align=None)),
        amount=28,dir=(0,1,0))
    # Restore the floor that carries the speaker stop. Its mouth opens
    # progressively as the wire entry flares away from the first bridge.
    underside=extrude(Pos(-70,0,0)*(Plane.YZ*Polygon(
        (-75.,-24.),(-50.,-24.),(-67.,-41.),(-75.,-41.),align=None)),
        amount=22,dir=(1,0,0))
    return body.cut(*bevel.intersect(underside).solids()).clean()
# The old 4.1 mm boss and 3 mm ring placed the Pi on the same -21.2 plane.
post_diameter = 6.4
deck_z, board_z, pilot_z = -28.3, -21.2, -29.3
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
        export_stl(oriented,path,tolerance=.006 if name.startswith("carrier") else .025,angular_tolerance=.085)
        mesh=trimesh.load_mesh(path)
        if name=='trial' and not mesh.is_volume:
            # OCC emits duplicate, zero-volume facets on the trimmed runner.
            parts=sorted(mesh.split(only_watertight=False),key=lambda ob:-abs(ob.volume))
            assert all(abs(ob.volume)<.00001 for ob in parts[1:])
            assert parts[0].is_volume and abs(mesh.volume-parts[0].volume)<.00001
            parts[0].export(path)
            mesh=trimesh.load_mesh(path)
        assert mesh.is_volume and len(mesh.split(only_watertight=False))==1,name
        export_step(original,out/'CAD'/(printable+'.step'))

if __name__=="__main__":
    if 'ring' in sys.argv:save('ring',make_trim(),'03 Centred pink frame',Rot(X=90))
    if 'panel' in sys.argv:save('panel',make_panel(),'01 Four screw daisy back',Rot(X=90))
    if 'body' in sys.argv:save('body',make_shell(),'02 Classic Four shell - face up')
