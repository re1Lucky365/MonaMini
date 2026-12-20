"""Mona desktop enclosure, millimetres. Requires build123d 0.14 and trimesh.
Run: python model.py EXPORT_DIRECTORY
The monitor's local XY plane is its face. Local +Y is up, +Z is toward the user.
"""
from math import cos, radians, sin
from pathlib import Path
import sys
from build123d import *
import trimesh

# Pi 5 with attached MPI3501-family display, eight switches and an internal GPIO link.
LCD_W, LCD_H = 86.0, 57.0             # tolerant envelope around 85.42 x 55.60 mm published PCB
GLASS_GAP = 1.0                       # radial window clearance, each side
STACK = 24.0                          # nominal installed stack; tune with shims, see guide
PI_X, PI_Y = -4.0, 0.0               # centre of Pi in monitor coordinates
LCD_X, LCD_Y = -4.5, -.4             # glass centre relative to monitor centre
SPACER = 3.0                          # removable ring on each mounting post
SCREEN_ANGLE, DECK_ANGLE = 82.0, 15.0
PITCH_X, PITCH_Y = 22.0, 19.05
SWITCH_CUT = 14.1
WING = 19.0                           # adds internal mic clearance at the left
MID = -WING/2
CASE_W, BASE_D, REAR = 118.+WING, 116., -52.
THROAT_X, THROAT_N = -55., -19.
TRAY_BOTTOM = -31.
SPEAKER_Y = (31., 85.)
FASTEN_X = (MID-CASE_W/2+5.2,MID+CASE_W/2-5.2)
FASTEN_Y = (6.5,BASE_D-6.5)
PANEL = Pos(0, 59, 79) * Rot(X=SCREEN_ANGLE)
DECK = Pos(0, 0, 23) * Rot(X=DECK_ANGLE)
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

def wide(rows):
    return Pos(MID,0,0)*profile([(z,w+WING,h,r) for z,w,h,r in rows])

def throat(outer=False):
    # Rectangular harness chase through the monitor, neck and keyboard roof.
    a,b=(12.5,10.) if outer else (9.5,7.)
    return box(THROAT_X-a,THROAT_X+a,-55.5 if outer else -70.,-40. if outer else -30.,THROAT_N-b,THROAT_N+b)

def make_monitor():
    outer=wide([(-52,107,72,6),(-37,115,80,7),(-2,115,80,7),(0,112,77,6)])
    hollow=wide([(-53,101.3,66.4,4),(-37,109.4,74.4,4.2),(-2.8,109.4,74.4,4.2)])
    body=outer-hollow
    body-=rounded(LCD_W+2*GLASS_GAP+1,LCD_H+2*GLASS_GAP+1,3,LCD_X,LCD_Y,-6,2)
    bezel=wide([(0,105,69,5.8),(.8,105,69,5.8),(1.8,103,67,5.1)])
    bezel-=rounded(LCD_W+2*GLASS_GAP,LCD_H+2*GLASS_GAP,2.5,LCD_X,LCD_Y,-1,4)
    for x in (-49-WING,49):
        for y in (-27,27):
            bezel+=cylinder(x,y,-2.0,.1,1.3)
            body-=cylinder(x,y,-4,1,1.5)
    body-=throat()
    # Open both layers of the face over the perforated front of the actual mic.
    for index,(x,h) in enumerate([(-64,11),(-60,17),(-56,20),(-52,17)]):
        grille=rounded(2.4,h,1.15,x,-1.1,-5,3)
        body-=grille
        bezel-=grille
    body-=shell_port(RIGHT,0,-27,29,20)
    for y in (20,25.5,31):
        body-=shell_port(RIGHT,y,-24,2.8,25,1.3)
    # Top connector opening runs in the insertion direction of the Pi USB-C and HDMI.
    top=Plane.XZ*Pos(10,-25)*RectangleRounded(76,30,3)
    body-=Pos(0,32,0)*extrude(top,amount=22,dir=(0,1,0))
    lid=wide([(-54.6,105.8,70.8,5.6),(-53.9,107,72,6),(-52,107,72,6)])
    for x in (-49.5-WING,49.5):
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
    for x in (-30,12):
        for z in (-13,-31):
            body+=disk_y(x,z,-40,-32.5,4.5)
            body-=disk_y(x,z,-41,-33.1,1.25)
    return body,bezel,lid,holes

def make_base():
    wall=2.8
    co=cos(radians(DECK_ANGLE))
    si=sin(radians(DECK_ANGLE))
    end=54
    knee=23+end*si/co
    coords=[(0,2.8),(BASE_D,2.8),(BASE_D,29),(62,29),(end,knee),(0,23)]
    raw=side_prism(MID-CASE_W/2,MID+CASE_W/2,coords)
    # Round the perimeter in side view, then ease the edges on both cheeks.
    raw=fillet(raw.edges().filter_by(Axis.X),2.8)
    ends=[e for e in raw.edges() if abs(e.center().X-MID)>CASE_W/2-.1]
    raw=fillet(ends,1.8)
    low=[(wall,-3),(BASE_D-wall,-3),(BASE_D-wall,26.2),(60.9,26.2),(end-.8,knee-3.15),(wall,23+wall*si/co-2.9)]
    base=raw-side_prism(MID-CASE_W/2+wall,MID+CASE_W/2-wall,low)
    plate=rounded(CASE_W-1.2,BASE_D-1.2,4.2,MID,BASE_D/2,0,2.8)
    for x in FASTEN_X:
        for y in FASTEN_Y:
            base+=cylinder(x,y,2.8,11.5,3.9)
            base-=cylinder(x,y,2.5,10.7,1.05)
            plate-=cylinder(x,y,-1,4,1.45)
            plate-=cylinder(x,y,-1,1.3,2.75)
    keys=[(MID+column*PITCH_X, y) for y in (17.,17.+PITCH_Y) for column in (-1.5,-.5,.5,1.5)]
    for x,y in keys:
        half=SWITCH_CUT/2
        base-=DECK*box(x-half,x+half,y-half,y+half,-8,2)
        base-=DECK*box(x-8.65,x+8.65,y-8.65,y+8.65,-8,-1.5)
    for x in (-30,12):
        base+=PANEL*box(x-6,x+6,-54.5,-40,-35.8,-8.2)
        for z in (-13,-31):
            base-=PANEL*disk_y(x,z,-65,-39,1.72)
            base-=PANEL*disk_y(x,z,-65,-43.1,3.4)
    base+=PANEL*throat(True)
    base-=PANEL*throat()
    # Pico lies horizontally on the removable floor, micro-USB pointing left.
    px=-47; py=57; pico_z=8.5
    for x in (px+2.,px+51.-2.4):
        for y in (py-5.7,py+5.7):
            plate+=cylinder(x,y,2.7,pico_z,2.25)
            plate-=cylinder(x,y,pico_z-4.8,pico_z+.2,.79)
    # Small rear side vents open into the electronics compartment. No USB side cut-out.
    for y in (88,94,100):
        vent=Plane.YZ*Pos(y,12)*RectangleRounded(2.8,11,1.3)
        base-=Pos(MID-CASE_W/2-2,0,0)*extrude(vent,amount=7,dir=(1,0,0))
    # Two isolated pads for small class-D output boards. Secure to the pads with
    # insulating mounting tape. Avoid traces and components when strapping a PCB.
    for ax in (-13.,13.):
        plate+=rounded(21.,19.,2.,ax,87.,2.7,5.0)
    # Alternative Waveshare WM8960 mounting (65 x 30 PCB, 58 x 23 hole centres).
    # Mount beside the Pico without adding the HAT to the display stack.
    for x in (28.5,51.5):
        for y in (42.5,100.5):
            plate+=cylinder(x,y,2.7,14.,3.)
            plate-=cylinder(x,y,6.,14.5,1.05)
    # Cable pass into the speaker tray; its four-wire plug can be threaded before assembly.
    plate-=rounded(17,10,2,10,68,-1,5)
    for x in (-48,-42,-36): 
        plate-=rounded(2.8,17,1.3,x,86,-1,4)
    return base,plate,keys

def make_audio():
    # Open-top speaker tray, below the removable electronics floor.
    tray=rounded(CASE_W-1.2,BASE_D-1.2,4.2,MID,BASE_D/2,TRAY_BOTTOM,0)
    tray-=rounded(CASE_W-6.8,BASE_D-6.8,2.2,MID,BASE_D/2,TRAY_BOTTOM+2.8,1)
    for x in FASTEN_X:
        for y in FASTEN_Y:
            tray+=cylinder(x,y,TRAY_BOTTOM+.1,0,4.8)
            tray-=cylinder(x,y,TRAY_BOTTOM-1,1,1.5)
            tray-=cylinder(x,y,TRAY_BOTTOM-1,-1.5,3.0)
    # Horizontal acoustic slots in the front apron, above the lower grille plenum.
    for cx in (MID-39.,MID+39.):
        for zz in (-22.5,-16.5,-10.5):
            groove=Plane.XZ*Pos(cx,zz)*RectangleRounded(31.,2.6,1.2)
            tray-=Pos(0,-1,0)*extrude(groove,amount=6,dir=(0,1,0))
    # A matched pair of upward-open cradles. End and side stops lie outside the
    # larger published envelope. Short shelves support ONLY the housing perimeter.
    for y in SPEAKER_Y:
        for sign in (-1,1):
            a=MID+sign*52.5
            tray+=box(a-1,a+1,y-14,y+14,TRAY_BOTTOM+2.6,TRAY_BOTTOM+8)
            edge=y+sign*23.9
            tray+=box(MID-31,MID+31,edge-.7,edge+.7,TRAY_BOTTOM+2.6,TRAY_BOTTOM+7)
            shelf=y+sign*20
            tray+=box(MID-45,MID+45,shelf-.9,shelf+.9,TRAY_BOTTOM+2.6,-25.6)
            for u in (-35,35):
                tray-=rounded(5.0,2.6,1.1,MID+u,y+sign*24.6,TRAY_BOTTOM-1,TRAY_BOTTOM+5)
        for u in range(-42,43,6):
            tray-=rounded(3.15,30,1.45,MID+u,y,TRAY_BOTTOM-1,TRAY_BOTTOM+3.1)
    # Skids leave a sound outlet beneath the grilles when Mona is on a desk.
    for x in (MID-CASE_W/2+9.,MID+CASE_W/2-9.):
        for y in (22.,94.):
            tray-=cylinder(x,y,TRAY_BOTTOM-1,TRAY_BOTTOM+2.7,1.55)
    skid=rounded(8.,91.,3.,0,58.,TRAY_BOTTOM-5,TRAY_BOTTOM)
    for y in (22.,94.):
        skid+=cylinder(0,y,TRAY_BOTTOM-.1,TRAY_BOTTOM+2.4,1.38)
    return tray,skid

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
    tray,skid=make_audio()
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
           ('pi-carrier',lid,PANEL,Pos()),('audio-tray',tray,Pos(),Pos())]
    for name,part,_,pose in parts:
        export_print(name,part,pose)
    export_print('audio-skid-print-two',skid,Pos())
    thinshim=cylinder(0,0,0,1,3.2)-cylinder(0,0,-1,2,1.4)
    export_print('adjustment-shim-1mm',thinshim,Pos())
    export_print('pi-spacer-print-four',shim,Pos())
    export_print('switch-fit-test',coupon,Pos())
    installed=[world*part for _,part,world,_ in parts]
    installed += [PANEL*Pos(x,y,PI_UNDER-SPACER)*shim for x,y in pi_holes]
    skids=[Pos(x,0,0)*skid for x in (MID-CASE_W/2+9.,MID+CASE_W/2-9.)]
    installed+=skids
    for i,a in enumerate(installed):
        for b in installed[i+1:]:
            common=sum(s.volume for s in a.intersect(b))
            assert common<.02, ('printed part interference',i,common)
    for (name,_,_,_),part in zip(parts,installed):
        part.label=name
        visual(name,part)
    for i,v in enumerate(skids): visual('skid-'+str(i+1),v)
    assembly=Compound(children=installed)
    export_step(assembly,OUT/'Mona desktop enclosure.step')
    # Board datum: USB receptacle face is x=-49.5 (85 mm PCB, 3 mm overhang).
    # The white USB-A plug is removed in this design. The photo measures ~13 mm
    # for the mic; the design and loaded-rear check use an 18 mm projection.
    mic=box(-67.5,-49.5,-12,10,PI_UNDER+.8,PI_UNDER+18.8)
    upper=box(-20,42,27,95,PI_UNDER+.5,PI_UNDER+10)
    card=box(37,78,-8,8,PI_UNDER-4,PI_UNDER-.5)
    wire=box(THROAT_X-7,THROAT_X+7,-57,-30,THROAT_N-4,THROAT_N+4)
    bounds=[('internal mic, 18 x 22 x 18',PANEL*mic),('power and HDMI',PANEL*upper),
            ('microSD',PANEL*card),('GPIO wiring channel',PANEL*wire)]
    for index,y in enumerate(SPEAKER_Y):
        bounds.append(('speaker '+str(index+1)+' full 100 x 45 x 21',
                       box(MID-50,MID+50,y-22.5,y+22.5,-25.6,-4.6)))
    for ax in (-13.,13.):
        bounds.append(('amplifier volume',box(ax-10.,ax+10.,78.,96.,5.,18.)))
    # Gross height includes component clearance; corner columns intentionally carry the board.
    hat_box=box(25,55,39,104,4.5,24.)
    for x in (28.5,51.5):
        for y in (42.5,100.5): hat_box-=cylinder(x,y,1,15,3.1)
    bounds.append(('WM8960 separate mount body allowance',hat_box))
    for label,env in bounds:
        vol=sum(s.volume for part in installed for s in part.intersect(env))
        print(label,'collision mm3',round(vol,3),flush=True)
        assert vol<.02, label
    # Full-size micro-USB connector access to Pico is via the removable floor for programming.
    # Probe the actual mic-to-front acoustic path as well as the enclosed parked envelope.
    for x in (-60.,-56.):
        path=cylinder(x,-1.1,-8.,4.,.8)
        assert sum(s.volume for part in [pod,bezel] for s in part.intersect(path))<.01
    mic_slide=box(-67.5,-49.5,-12,10,-76,PI_UNDER+18.8)
    assert sum(s.volume for s in pod.intersect(mic_slide))<.02
    print('loaded rear entry and microphone acoustic passages clear',flush=True)
    # Verify the LCD body can slide past fastener bosses during rear loading.
    loading=rounded(LCD_W,LCD_H,1.2,LCD_X,LCD_Y,-75,-1.2)
    collision=sum(s.volume for s in pod.intersect(loading))
    print('rear LCD insertion collision mm3',round(collision,3),flush=True)
    assert collision < .02
    # These visual proxies are excluded from all fabrication exports.
    glass=rounded(LCD_W,LCD_H,1.2,LCD_X,LCD_Y,-2.3,-1.2)
    active=rounded(73.44,48.96,.8,LCD_X,LCD_Y,-1.18,-1.08)
    visual('glass',PANEL*glass); visual('pixels',PANEL*active)
    for i,(x,y) in enumerate(keys):
        cap=profile([(0,17.8,17.8,1.6),(3.2,17.9,17.9,1.8),(8.2,14.8,14.8,2.1)])
        visual('key-'+str(i+1),DECK*Pos(x,y,2.3)*cap)
    print('assembly extents',assembly.bounding_box().size,flush=True)

if __name__=='__main__':
    main()
