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
out=parent/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Rear power'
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
fasteners=[(x,y) for x in (X-46,X+46) for y in (Y-35,Y+35)]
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
    return Pos(X+sign*52.25,Y,SZ-slide)*Rot(Y=-sign*90)*Pos(0,0,-rear)
rearfix=[(X+dx,Y+sy*53.15) for sy in (-1,1) for dx in (-39.75,0.,39.75)]
# Match the measured carrier B pattern, including the offset corner.
# This is a print-dependent smooth fit. There is no nominal thread interference.
mount_bore=3.00
def lip(sign,u,v,sy,a,b,z0,z1):
    u-=10; v-=10
    return box(*sorted((X+sign*u,X+sign*v)),*sorted((6+sy*a,6+sy*b)),z0,z1)
def flank(sign,y,z,w,d,r):
    return Pos(X+sign*50,0,0)*extrude(Plane.YZ*Pos(y,z)*RectangleRounded(w,d,r),amount=26,dir=(sign,0,0))
def make_panel(style=None):
    from vents import pattern,selected
    if style is None:style=selected
    # 4.75 mm rim, 3 mm vent web. The rebate preserves the old speaker stops.
    p=skin([(-85.5,109.8,114.,7.4),(-85.2,110.4,114.6,7.7),(-80.75,110.4,114.6,7.7)])
    cavity=box(X-45,X+45,Y-49.45,Y+49.45,-82.5,-80)
    for sign in (-1,1):
        cavity+=box(*sorted((X+sign*44.6,X+sign*53.25)),Y-53.55,Y+53.55,-82.5,-80)
    p-=cavity
    for x,y in rearfix:
        p-=cy(x,y,-86,-82.25,3.15)
        p-=cy(x,y,-86,-80.,mount_bore/2)
    vents=[]
    for u,v,length,width,ang in pattern(style):
        vents.append(cy(X+u,Y+v,-86,-82,width/2) if length==width else slot(X+u,Y+v,-86,-82,length,width,ang))
    # Rounded slot drops over an already-plugged lead at the lower rear corner.
    opening=cy(-38.5,-47.45,-86.,-80.,3.20)+box(-41.3,-35.7,-53.,-47.45,-86.,-80.)
    return p.cut(*vents,opening).clean()
def ramp_y(x,sy,w,inner,z0,length):
    # Grow ledges from the case walls at <=45 degrees in the face-down slice.
    edge=6+sy*55.38
    return extrude(Pos(x-w/2,0,0)*(Plane.YZ*Polygon((6+sy*inner,z0),(edge,z0),(edge,z0+length),align=None)),amount=w,dir=(1,0,0))
def skin(rows):
    return loft([Pos(X,Y,z)*RectangleRounded(w,h,r) for z,w,h,r in rows],ruled=True)
def make_surround():
    # All profile widths are full widths. Broad seat, soft roll-over and a flared view into the LCD.
    rim=skin([(4,107.2,78.2,13.3),(4.45,108.1,79.1,13.75),(7.65,108.1,79.1,13.75),
              (8.35,107.7,78.7,13.55),(8.95,106.6,77.6,13),(9.25,105.2,76.2,12.3),
              (9.32,104,75,11.7)])
    return rim-skin([(3.8,83.5,54.4,7.4),(4.7,83.5,54.4,7.4),(5.5,84.5,55.4,7.65),
                     (8.42,94.2,65.2,10.1),(9.0,96.9,67.9,10.6),(9.23,98.9,69.9,10.95),(9.45,101.4,72.4,11.3)])
# Six-petal orange inlay. The cream of the front shows through the centre.
BX,BY=X,Y-47.5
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
def slot_length(k):
    r=(WIDE-SLIT)/2
    h=max(0.,abs(k)*PITCH-HALF_SPAN)
    return SLIT+2*sqrt(r*r-h*h)
def make_test():
    # Glue-free, one-piece test. Only the portion of the shell facing the glass
    # and the throat of the pink insert are kept. The carrier sits at production Z.
    bezel=rr(X,Y,1.2,4.7,97.6,68.6,6.35)
    for x,y in fasteners:
        # Rounded ears attach the posts without touching the display pocket.
        bezel+=cy(x,y,1.2,4.7,4.75)
        bezel+=cy(x,y,-28.3,1.42,4.0)
        bezel-=cy(x,y,-28.6,-17.6,mount_bore/2)
    bezel-=rr(X,Y,0,4.0,89,60,2.5)
    bezel-=rr(X,Y,3.9,5.3,83.5,54.4,7.4)
    # Centre notch marks the power socket edge, even when viewed from behind.
    bezel-=cy(X,Y+34.6,.8,5.,1.9)
    return bezel.clean()
def cable(radius):
    import math
    start=Vector(-23.4,42.3,-17.4)
    r=16.6
    q=14.
    a=math.atan2(q,r)+math.asin((16.2-q)/math.hypot(q,r))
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
    h=turn(end,(0,0,-1),(1,0,0),15.5)
    j=turn(h,(1,0,0),(0,-1,0),15.5)
    k=Vector(-9.,-32.45,j.Z)
    edges.append(Edge.make_line(j,k))
    b=turn(k,(0,-1,0),(-1,0,0),15.)
    c=turn(b,(-1,0,0),(0,0,-1),14.5)
    edges.append(Edge.make_line(c,(-38.5,-47.45,-116.)))
    path=Wire(edges)
    return sweep(Plane(origin=start,z_dir=(-1,0,0))*Circle(radius),path=path)

def finish_route(body):
    # Keep the entire ceiling flat. The only relief is near the bottom exit.
    lower=cable(2.9).intersect(box(-65.,15.,-60.,-24.,-120.,-25.))
    return body.cut(*lower.solids()).clean()

def make_shell():
    # Rounded front lip retreats into a single body. The rear is 21.6 mm narrower.
    body=skin([(7.6,124.8,107.2,15.3),(5.15,130.4,112.8,18.1),
               (2.7,134.55,116.95,20.175),(.6,136.4,118.8,21.1),
               (-1.1,136.8,119.2,21.3),(-5.,136.8,119.2,21.3),
               (-10,136.2,117.2,19.9),(-14.8,135.1,115.2,18.15),
               (-32.8,125.8,115.2,14.5),(-61.,115.8,115.2,10.15),
               (-68.,115.2,115.2,9.5),(-75.5,115.2,119.4,10.3),(-85.5,115.2,119.4,10.3),(-86.,114.2,118.4,9.8)])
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
    body-=skin([(1.2,130,112,18.3),(-6,130,112,17.8),(-14.8,129.2,110,15.1),
                (-32.8,119.5,110,11.6),(-61.,108.8,110,5.95),(-68,108,110,5.5),(-87,108,110,5.5)])
    # Inset back, 0.4 clearance per edge. Keep the original six screw datums.
    body-=rr(X,Y,-87.,-80.75,111.2,115.4,8.1)
    body-=box(-64.5,-45.5,-99,0,-26,-12)
    # Central mounting shelf for a separately printed surround. Retain flat glass clearance.
    body-=rr(X,Y,.45,4.05,89,60,2.5)
    body-=rr(X,Y,4.,10.,108.78,79.78,14.09)
    cuts=[extrude(Pos(0,0,6.4)*bloom_face(.24),amount=2.)-cy(BX,BY,6.,9.,1.48)]
    for sign in (-1,1):
        for v,l in [(1.9,30),(-1.9,23)]:
            cuts.append(slot(X+sign*(10.2+l/2),BY+v,-.25,8.4,l,1.65))
    # Both side walls are uninterrupted except for the oblong speaker grilles.
    # Restore the roof over the unused ports. Keep the cooling slots.
    # Lower exit below the speaker. No roof relief.
    cuts.append(cy(-38.5,-47.45,-82.,-55.,3.25))
    # Fifteen parallel slots share only the end planes of the side grilles.
    for i in range(-7,8):
        cuts.append(Pos(0,36,0)*extrude(Plane.XZ*Pos(X+i*5.65,SZ)*SlotOverall(WIDE,2.8,rotation=90),amount=43,dir=(0,1,0)))
    for sign in (-1,1):
        for k in range(-8,9):
            slot_face=Plane.YZ*Pos(Y+k*PITCH,SZ)*SlotOverall(slot_length(k),SLIT,rotation=90)
            cuts.append(Pos(X+sign*43,0,0)*extrude(slot_face,amount=32,dir=(sign,0,0)))
    body=body.cut(*cuts).clean()
    for sign in (-1,1):
        for sy in (-1,1):
            if sign==-1 and sy==-1:
                # Leave an unbroken passage above the keyboard cable chase. The
                # lower left shoulder braces against the last 2 mm of the rail.
                body+=ramp_y(X+sign*49.55,sy,7.3,50.75,-31.35,5.0)
                body+=lip(sign,55.9,64.35,sy,50.9,54.1,-33.45,-31.25)
            else:
                body+=ramp_y(X+sign*49.55,sy,7.3,48.25,-29.4,8.0)
                body+=lip(sign,55.9,64.35,sy,48.4,54.1,-33.45,-29.3)
            body+=lip(sign,56,59.,sy,51.05,55.4,-80.70,-33.3)
            body+=lip(sign,57.95,62.95,sy,53.2,55.4,-80.70,-33.3)
            body+=lip(sign,62.67,64.3,sy,50.85,54.1,-80.70,-33.3)
    for x,y in fasteners:
        if (x,y)==fasteners[3]:
            # Retain the carrier hole. A short rearward T-shaped brace leaves
            # the power cable entirely in front of the plastic and screw tip.
            boss=cy(x,y,-28.3,-23.65,4.5)
            web=box(x-4.2,x+4.2,y,62.3,-28.3,-23.65)
            arm=box(x,51.95,y-4.,y+4.,-28.3,-24.45)
            # A triangular web spreads the load over the inside of the roof.
            flank_web=extrude(Pos(0,0,-28.3)*Polygon((x-4.,y+2.),(x-12.0,62.),(x-2.,62.),align=None),amount=4.65,dir=(0,0,1))
            body=body.fuse(boss,web,arm,flank_web)
            body-=cy(x,y,-29.,-23.4,mount_bore/2)
            continue
        if (x,y)==fasteners[0]:
            body+=cy(x,y,-28.3,1.45,4.35)
            body-=cy(x,y,-29,-17.6,mount_bore/2)
            continue
        a=1 if x>X else -1
        body+=box(*sorted((x,x+a*15.8)),y-4.,y+4.,-28.3,-15.9)
        body+=cy(x,y,-28.3,-15.9,4.5)
        edge=X+a*61.8
        body+=extrude(Pos(0,y-4.5,0)*(Plane.XZ*Polygon((x-a*4.62,-16.),(edge,-16.),(X+a*65.5,1.5),align=None)),amount=9,dir=(0,1,0))
        body-=cy(x,y,-29,-17.6,mount_bore/2)
    for x,y in rearfix:
        sy=1 if y>Y else -1
        body+=box(x-4.6,x+4.6,*sorted((Y+sy*50.55,Y+sy*56.25)),-80.75,-66.2)
        body+=ramp_y(x,sy,9.2,50.55,-66.3,5.45)
        body-=cy(x,y,-81.0,-68.25,mount_bore/2)
    # Open only the underside. Retain the entire M3 boss and both speaker rails.
    from wire_slot import cut
    # Leave a loading path through the new lower return for the prewired pair.
    body=body.cut(cut(),box(-37.05,-21.65,-63,-43,-87.5,-80.74)).clean()
    assert abs(body.bounding_box().min.Z+86)<.001
    return finish_route(body)
# The old 4.1 mm boss and 3 mm ring placed the Pi on the same -21.2 plane.
post_diameter = 6.4
deck_z, board_z, pilot_z = -28.3, -21.2, -29.3
fit_offsets = {'A':.06, 'B':.12, 'C':.18}
def post_thread(key):
    # Copy the coupon's 0.45 mm pitch and flank offsets, extending the helix
    # from the entry plane into the blind bore. Use identical crest truncation.
    pitch = .45
    r_high = 1.25+fit_offsets[key]
    r_low = r_high-5*sqrt(3)*pitch/16
    r0 = r_low-.045
    h = pitch/16
    b = h+(r_high-r0)/sqrt(3)
    start = board_z-4.08-.62-7*pitch
    path=Helix(pitch,19*pitch,r_high,center=(0,0,start))
    section=Plane.XZ*Polygon((r0,start-b),(r_high,start-h),(r_high,start+h),(r0,start+b),align=None)
    groove=sweep(section,path=path,is_frenet=True)
    core=cy(0,0,pilot_z,board_z+1.5,r_low)
    lead=cone(0,0,board_z-.57,board_z+.08,r_low-.05,1.75)
    tool=core.fuse(groove,lead)
    assert tool.is_valid and len(tool.solids())==1
    return tool

def make_carrier(key='B'):
    # The rear side is flat for printing. The amps stay inside the keyboard.
    s=rr(X,Y,-30.7,-28.3,103,81,5.0)
    for x,y in pi_holes:
        s+=cy(x,y,deck_z-.15,board_z,post_diameter/2)
    for x,y in fasteners:s-=cy(x,y,-31.5,-27.5,mount_bore/2)
    for x in (X-10.,X+10.):
        for sy in (-1,1):
            s-=rr(x,Y+sy*17.5,-32,-28,9.,7.,2.)
    for x in (X-31,X-25.8,X+25.8,X+31):
        s-=slot(x,Y,-32,-28,29,2.8,90)
    for sy in (-1,1):
        for x in (X-14,X,X+14):
            s-=slot(x,Y+sy*31.5,-32,-28,11.,3.2)
    tool=post_thread(key)
    return s.cut(*[Pos(x,y,0)*tool for x,y in pi_holes]).clean()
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
        export_stl(oriented,path,tolerance=.006 if name.startswith("carrier") else .025,angular_tolerance=.085)
        mesh=trimesh.load_mesh(path)
        assert mesh.is_volume and len(mesh.split(only_watertight=False))==1,name
        export_step(original,out/'CAD'/(printable+'.step'))
def build():
    parts=sys.argv[2:] or ['body']
    if 'test' in parts:save('test',make_test(),'00 LCD fit frame',Rot(X=180))
    if 'variants' in parts:
        from vents import choices,selected
        for i,style in enumerate(choices):
            if style!=selected:save('option'+str(i),make_panel(style),f'0{7+i} Optional M3 back - '+style)
    if 'frame' in parts:save('frame',make_frame(),'01 M4 side frame - print two')
    for key in 'BAC':
        if 'carrier' in parts or key in parts:
            save('carrier'+('' if key=='B' else key),make_carrier(key),'03 Pi carrier - full posts '+key)
    if 'panel' in parts:save('panel',make_panel(),'04 Daisies - M3 and round cord seat')
    if 'speaker' in parts:
        s=spk(0)
        save('speaker',s)
        export_step(Pos(0,0,-front)*s,out/'CAD'/'Speaker - reconstructed fit model.step')
    if 'ring' in parts:save('ring',make_surround(),'05 Blush bezel')
    if 'badge' in parts:save('badge',make_badge(),'06 Tangerine flower')
    if 'body' in parts:save('body',make_shell(),'02 Mona - M3x6 carrier and back',Rot(X=180))
if __name__=='__main__':build()
