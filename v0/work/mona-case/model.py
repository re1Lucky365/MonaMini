"""Mona desktop enclosure, millimetres. Requires build123d 0.14 and trimesh.
Run: python model.py EXPORT_DIRECTORY
The monitor's local XY plane is its face. Local +Y is up, +Z is toward the user.
"""
from math import cos, radians, sin
from pathlib import Path
import sys
from build123d import *
import trimesh

# Change these after measuring the actual GPIO display.
LCD_W, LCD_H = 86.0, 57.0             # outside glass envelope, provisional
GLASS_GAP = 1.0                       # radial window clearance, each side
STACK = 24.0                          # Pi PCB underside to front of glass
PI_X, PI_Y = -4.0, 0.0               # centre of Pi in monitor coordinates
LCD_X, LCD_Y = -2.0, 0.0             # glass centre relative to monitor centre
SPACER = 3.0                          # removable ring on each mounting post
SCREEN_ANGLE, DECK_ANGLE = 82.0, 15.0
PITCH_X, PITCH_Y = 22.0, 19.05
SWITCH_CUT = 14.1
CASE_W, BASE_D, REAR = 118., 116., -52.
PANEL = Pos(0, 59, 73) * Rot(X=SCREEN_ANGLE)
DECK = Pos(0, 0, 17) * Rot(X=DECK_ANGLE)
PI_UNDER = -1.2 - STACK
RIGHT, LEFT = 1, -1
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("case-exports")
OUT.mkdir(parents=True, exist_ok=True)
DISPLAY = OUT / "display-model"
DISPLAY.mkdir(exist_ok=True)

def box(x0,x1,y0,y1,z0,z1):
    return Pos(x0,y0,z0)*Box(x1-x0,y1-y0,z1-z0,align=(Align.MIN,)*3)

def cylinder(x,y,z0,z1,r):
    return Pos(x,y,z0)*Cylinder(r,z1-z0,align=(Align.CENTER,Align.CENTER,Align.MIN))

def disk_y(x,z,y0,y1,r):
    return Pos(x,y0,z)*Rot(X=-90)*Cylinder(r,y1-y0,align=(Align.CENTER,Align.CENTER,Align.MIN))

def rounded(w,h,r,x,y,z0,z1):
    return extrude(Pos(x,y,z0)*RectangleRounded(w,h,r),amount=z1-z0)

def profile(rows):
    return loft([Pos(0,0,z)*RectangleRounded(w,h,r) for z,w,h,r in rows],ruled=True)

def side_prism(x0,x1,coords):
    face=Plane.YZ*Polygon(*coords,align=None)
    return Pos(x0,0,0)*extrude(face,amount=x1-x0,dir=(1,0,0))

def shell_port(side,cy,cz,height,depth,r=2.5):
    # Rounded rectangular cuts across X. Sketch X is monitor Y, sketch Y is monitor Z.
    face=Plane.YZ*Pos(cy,cz)*RectangleRounded(height,depth,r)
    return Pos(35*side,0,0)*extrude(face,amount=42,dir=(side,0,0))

def make_monitor():
    outer=profile([(-52,107,72,6),(-37,115,80,7),(-2,115,80,7),(0,112,77,6)])
    hollow=profile([(-53,101.3,66.4,4),(-37,109.4,74.4,4.2),(-2.8,109.4,74.4,4.2)])
    body=outer-hollow
    body-=rounded(LCD_W+2*GLASS_GAP+1,LCD_H+2*GLASS_GAP+1,3,LCD_X,LCD_Y,-6,2)
    bezel=profile([(0,105,69,5.8),(.8,105,69,5.8),(1.8,103,67,5.1)])
    bezel-=rounded(LCD_W+2*GLASS_GAP,LCD_H+2*GLASS_GAP,2.5,LCD_X,LCD_Y,-1,4)
    for x in (-49,49):
        for y in (-27,27):
            bezel+=cylinder(x,y,-2.0,.1,1.3)
            body-=cylinder(x,y,-4,1,1.5)
    body-=shell_port(LEFT,0,-23.5,65,34)
    body-=shell_port(RIGHT,0,-27,29,20)
    for y in (20,25.5,31):
        body-=shell_port(RIGHT,y,-24,2.8,25,1.3)
    # Top connector opening runs in the insertion direction of the Pi USB-C and HDMI.
    top=Plane.XZ*Pos(10,-25)*RectangleRounded(76,30,3)
    body-=Pos(0,32,0)*extrude(top,amount=22,dir=(0,1,0))
    lid=profile([(-54.6,105.8,70.8,5.6),(-53.9,107,72,6),(-52,107,72,6)])
    for x in (-49.5,49.5):
        for y in (-30.5,30.5):
            body+=cylinder(x,y,-52,-44,4.4)
            body-=cylinder(x,y,-53,-45,1.05)
            lid-=cylinder(x,y,-56,-51,1.45)
    holes=[(PI_X+dx,PI_Y+dy) for dx in (-19.,39.) for dy in (-24.5,24.5)]
    for x,y in holes:
        lid+=cylinder(x,y,-52.2,PI_UNDER-SPACER,3.35)
        lid-=cylinder(x,y,PI_UNDER-SPACER-9,PI_UNDER+1,1.05)
    for x in (-33,-25,-17,-9,-1,7,15,23,31):
        lid-=rounded(3.2,25,1.5,x,0,-56,-51)
    for x in (-30,30):
        for z in (-13,-31):
            body+=disk_y(x,z,-40,-32.5,4.5)
            body-=disk_y(x,z,-41,-33.1,1.25)
    return body,bezel,lid,holes

def make_base():
    wall=2.8
    co=cos(radians(DECK_ANGLE))
    si=sin(radians(DECK_ANGLE))
    end=54
    knee=17+end*si/co
    coords=[(0,2.8),(BASE_D,2.8),(BASE_D,23),(62,23),(end,knee),(0,17)]
    raw=side_prism(-CASE_W/2,CASE_W/2,coords)
    # Round the perimeter in side view, then ease the edges on both cheeks.
    raw=fillet(raw.edges().filter_by(Axis.X),2.8)
    ends=[e for e in raw.edges() if abs(e.center().X)>CASE_W/2-.1]
    raw=fillet(ends,1.8)
    low=[(wall,-3),(BASE_D-wall,-3),(BASE_D-wall,20.2),(60.9,20.2),(end-.8,knee-3.15),(wall,17+wall*si/co-2.9)]
    base=raw-side_prism(-CASE_W/2+wall,CASE_W/2-wall,low)
    plate=rounded(CASE_W-1.2,BASE_D-1.2,4.2,0,BASE_D/2,0,2.8)
    for x in (-CASE_W/2+5.2,CASE_W/2-5.2):
        for y in (6.5,BASE_D-6.5):
            base+=cylinder(x,y,2.8,11.5,3.9)
            base-=cylinder(x,y,2.5,10.7,1.05)
            plate-=cylinder(x,y,-1,4,1.45)
            plate-=cylinder(x,y,-1,1.3,2.75)
    keys=[(column*PITCH_X, y) for y in (17.,17.+PITCH_Y) for column in (-1.5,-.5,.5,1.5)]
    for x,y in keys:
        half=SWITCH_CUT/2
        base-=DECK*box(x-half,x+half,y-half,y+half,-8,2)
        base-=DECK*box(x-8.65,x+8.65,y-8.65,y+8.65,-8,-1.5)
    for x in (-30,30):
        base+=PANEL*box(x-6,x+6,-54.5,-40,-35.8,-8.2)
        for z in (-13,-31):
            base-=PANEL*disk_y(x,z,-65,-39,1.72)
            base-=PANEL*disk_y(x,z,-65,-43.1,3.4)
    # Pico lies horizontally on the removable floor, micro-USB pointing left.
    px=-54; py=72; pico_z=8.5
    for x in (px+2.,px+51.-2.4):
        for y in (py-5.7,py+5.7):
            plate+=cylinder(x,y,2.7,pico_z,2.25)
            plate-=cylinder(x,y,pico_z-4.8,pico_z+.2,.79)
    base-=shell_port(LEFT,py,11.8,22,15,2)
    for x in (-31,-23,-15,-7,1,9,17,25,33):
        plate-=rounded(3.2,21,1.5,x,95,-1,4)
    return base,plate,keys

def classify(shape):
    assert len(shape.solids())==1 and shape.is_valid, 'Non-manifold or disconnected part'
    return shape

def export_print(name,part,pose):
    p=classify(pose*part)
    p=Pos(0,0,-p.bounding_box().min.Z)*p
    path=OUT/(name+'.stl')
    export_stl(p,path,tolerance=.055,angular_tolerance=.13)
    mesh=trimesh.load_mesh(path)
    assert mesh.is_watertight and mesh.is_winding_consistent and len(mesh.split(only_watertight=False))==1, name
    print(name,'watertight',mesh.bounds.round(2).tolist(),flush=True)

def visual(name,part):
    export_stl(part,DISPLAY/(name+'.stl'),tolerance=.09,angular_tolerance=.14)

def main():
    pod,bezel,lid,pi_holes=make_monitor()
    base,floor,keys=make_base()
    assert len(keys) == 8 and len(set(keys)) == 8
    for x,y in keys:
        # A switch-size square must pass through the clip ledge in every position.
        plug=DECK*box(x-7.045,x+7.045,y-7.045,y+7.045,-6,2)
        assert sum(s.volume for s in base.intersect(plug)) < .01
    print('Eight distinct MX cutouts verified in the keyboard shell', flush=True)
    shim=cylinder(0,0,0,SPACER,3.2)-cylinder(0,0,-1,SPACER+1,1.4)
    coupon=box(-11,11,-11,11,0,1.5)-box(-SWITCH_CUT/2,SWITCH_CUT/2,-SWITCH_CUT/2,SWITCH_CUT/2,-1,2)
    parts=[('keyboard-shell',base,Pos(),Pos()),('base-cover',floor,Pos(),Pos()),
           ('monitor-shell',pod,PANEL,Rot(X=180)),('screen-trim',bezel,PANEL,Rot(X=180)),
           ('pi-carrier',lid,PANEL,Pos())]
    for name,part,_,pose in parts:
        export_print(name,part,pose)
    export_print('pi-spacer-print-four',shim,Pos())
    export_print('switch-fit-test',coupon,Pos())
    installed=[world*part for _,part,world,_ in parts]
    installed += [PANEL*Pos(x,y,PI_UNDER-SPACER)*shim for x,y in pi_holes]
    for i,a in enumerate(installed):
        for b in installed[i+1:]:
            common=sum(s.volume for s in a.intersect(b))
            assert common<.02, ('printed part interference',i,common)
    for (name,_,_,_),part in zip(parts,installed):
        part.label=name
        visual(name,part)
    assembly=Compound(children=installed)
    export_step(assembly,OUT/'Mona desktop enclosure.step')
    # Conservative straight connector bodies swept out to free air.
    usb=box(-110,-46, -26,26, PI_UNDER+1, PI_UNDER+17.5)
    upper=box(-20,42,27,95,PI_UNDER+.5,PI_UNDER+10)
    card=box(37,78,-8,8,PI_UNDER-4,PI_UNDER-.5)
    pico_plug=(box(-110,-55.3,64,80,6.5,18) + box(-55.4,-51.5,68,76,9.8,12.4))
    for label,env in [('Pi USB and Ethernet',PANEL*usb),('Power and HDMI',PANEL*upper),('microSD',PANEL*card),('Pico USB',pico_plug)]:
        vol=sum(s.volume for part in installed for s in part.intersect(env))
        print(label,'insertion-envelope collision mm3',round(vol,3),flush=True)
        assert vol<.02, label
    # Verify the LCD body can slide past fastener bosses during rear loading.
    loading=rounded(LCD_W,LCD_H,1.2,LCD_X,LCD_Y,-75,-1.2)
    collision=sum(s.volume for s in pod.intersect(loading))
    print('rear LCD insertion collision mm3',round(collision,3),flush=True)
    assert collision < .02
    # These visual proxies are excluded from all fabrication exports.
    glass=rounded(LCD_W,LCD_H,1.2,LCD_X,LCD_Y,-2.3,-1.2)
    active=rounded(74,49.4,.8,LCD_X,LCD_Y,-1.18,-1.08)
    visual('glass',PANEL*glass); visual('pixels',PANEL*active)
    for i,(x,y) in enumerate(keys):
        cap=profile([(0,17.8,17.8,1.6),(3.2,17.9,17.9,1.8),(8.2,14.8,14.8,2.1)])
        visual('key-'+str(i+1),DECK*Pos(x,y,2.3)*cap)
    print('assembly extents',assembly.bounding_box().size,flush=True)

if __name__=='__main__':
    main()
