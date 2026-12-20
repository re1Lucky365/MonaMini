"""Taller CRT housing and detachable dock for the existing left-knob keyboard."""
from pathlib import Path
import sys, json
from build123d import Pos, Rot, Plane, RectangleRounded, Polygon, loft, extrude, import_brep, export_brep, export_stl
import numpy as np
import trimesh
here=Path(__file__).resolve().parent
import importlib.util
root=here.parents[2]
keyboard=here.parent
keyboard_qa=keyboard/'checks/left-knob-inset-floor'
sys.path.insert(0,str(keyboard))
import landscape
source=root/'work/mona-case/amp-revision/model.py'
spec=importlib.util.spec_from_file_location('mona_case',source)
c=importlib.util.module_from_spec(spec)
argv=sys.argv
sys.argv=[str(source),str(keyboard/'checks/tall-crt')]
try:
    spec.loader.exec_module(c)
finally:
    sys.argv=argv
out=root/'outputs/Mona 3.5-inch retro case/Tall CRT - lift-off Pi housing'
qa=here.parent/'checks/tall-crt'
for folder in [out,qa,qa/'render']:
    folder.mkdir(parents=True,exist_ok=True)
old=out.parent/'Monitor and speaker'
lift=26.
head=Pos(0,lift,0)
shell_pose=c.PANEL*head
def profile(rows):
    return loft([Pos(x,y,z)*RectangleRounded(w,h,r) for z,x,y,w,h,r in rows],ruled=True)
def neck(rows):
    return loft([Pos(0,y,0)*(Plane.XZ*Pos(x,z)*RectangleRounded(w,d,r))
                 for y,x,z,w,d,r in rows],ruled=True)
def key_profile(points,y,h):
    return extrude(Pos(0,y,0)*(Plane.XZ*Polygon(*points,align=None)),amount=h,dir=(0,1,0))
def slot(x0,x1,ypad=1.96,zpad=2.85):
    return c.box(x0,x1,-29.8-ypad,-29.8+ypad,-22.-zpad,-22.+zpad)
b=c.box
def mounting_tongue(x):
    tab=neck([(-36.,x,-22,7.2,13.6,1.4),(-24.3,x,-22,7.2,13.6,1.4),(-23.3,x,-22,5.8,12.2,1.)])
    return tab-slot(x-5,x+5)
def build():
    _,_,carrier,_=c.make_monitor()
    rear,carrier=landscape.make_rear(c,carrier)
    mid=c.MID
    hull=[(-52,mid,0,126,72,6),(-39,mid,-1,128,80,5),(-19,mid,-2.0,132,93,4.3),(-2,mid,-1.5,134,99,4.3),(0,mid,-1.5,132,97,3.7)]
    inside=[(-52.1,mid,0,120.4,66.4,3.7),(-39,mid,-1,122.4,74.4,3),(-19,mid,-2,126.4,87.4,2.8),(-2.8,mid,-1.5,128.3,93.1,2.5)]
    body=profile(hull)
    # The saddle uses the two pairs of existing holes and the existing wire chimney.
    saddle=neck([(-40,-18,-22,98,31,3),(-35.8,-18,-22,98,31,3)])
    for x in (-30.,12.):
        for z in (-31.,-13.):
            saddle-=c.disk_y(x,z,-41,-35.2,1.8)
        saddle-=b(x-1.65,x+1.65,-37.25,-35.7,-32.65,-11.35)
    passage=b(-64.5,-45.5,-71,25,-26,-12)
    saddle-=passage
    for x in (-23.,19.):
        saddle+=mounting_tongue(x)
    # The pedestal seats flat on the dock. It carries the lock in double shear at each tongue.
    foot=neck([(-35.8,-18,-22,98,31,3),(-34.6,-18,-22,101,34,3),
               (-27.0,-18,-22,101,34,3),(-18,-17,-21,106,39,3.5),(-10,-15,-21,111,40,4)])
    for x in (-23.,19.):
        foot-=neck([(-36.,x,-22,8.35,14.75,1.5),(-35.,x,-22,8.,14.4,1.5),(-22.85,x,-22,8.,14.4,1.5)])
    foot-=slot(-30,36)
    # A shallow pocket receives the spring bump only once the pin is fully inserted.
    foot-=b(23.5,28.6,-31.8,-27.8,-19.25,-18.4)
    for xmin,xmax in [(-42.,-31.),(-13.,7.)]:
        foot-=b(xmin,xmax,-36.2,-8.5,-37,-26)
        foot-=b(xmin,xmax,-36.2,-8.5,-18,-7)
    body+=head.inverse()*foot
    body-=profile(inside)
    body-=head.inverse()*passage
    body-=c.rounded(89,60,2.5,c.LCD_X,c.LCD_Y,-4,2)
    for x in (-68.5,49.5):
        for y in (-30.5,30.5):
            body+=c.cylinder(x,y,-52,-44,4.4)
            body-=c.cylinder(x,y,-53,-45,1.05)
    for y,w,d in [(-19,17,24),(-1.1,16.4,24),(17.8,19,27)]:
        body-=c.shell_port(-1,y,-16.5 if y>0 else -16,w,d,1.8)
    body-=c.shell_port(1,0,-27.,32.,22.,3.2)
    for y in (21,27,33):
        body-=c.shell_port(1,y,-26,2.8,24,1.3)
    bay=extrude(Plane.XZ*Pos(12.9,-21.4)*RectangleRounded(47.6,16.8,2.2),amount=35,dir=(0,1,0))
    body-=Pos(0,30.5,0)*bay
    for x in (-59.,-53.,-47.,-41.,-35.):
        body-=Pos(0,29.,0)*extrude(Plane.XZ*Pos(x,-22)*RectangleRounded(2.6,16.,1.2),amount=33,dir=(0,1,0))
    # A deep splayed bezel frames the original, unscaled flat LCD.
    trim=profile([(0,-4.5,-.4,109,76,4.3),(1.5,-4.5,-.4,109,76,4.3),
                  (7.3,-4.5,-.4,107,74,3.7),(8.3,-4.5,-.4,105,72,3.3)])
    trim-=profile([(-.2,-4.5,-.4,91.9,63.,3.5),(1.3,-4.5,-.4,91.9,63.,3.5),
                   (7.5,-4.5,-.4,97.4,68,3.),(8.5,-4.5,-.4,98.7,69.3,3.)])
    for x in (-54.,45.):
        for y in (-31.5,30.7):
            trim+=c.cylinder(x,y,-1.9,.12,1.15)
            body-=c.cylinder(x,y,-2.6,.1,1.45)
    for x,h in [(-65.,10.),(-61.,16.),(-57.,19.),(-53.,15.)]:
        opening=c.rounded(2.4,h,1.1,x,-1.,-4,10.)
        body-=opening
        trim-=opening
    ring=c.rounded(90.9,61.9,3.75,c.LCD_X,c.LCD_Y,0,1.0)-c.rounded(88.2,59.2,2.5,c.LCD_X,c.LCD_Y,-1,2)
    for y in (-41.4,-44.2):
        body-=c.rounded(60.,1.25,.6,-32.,y,-.85,1)
    badge=c.rounded(22.,6.1,1.,30.,-42.4,0,1.8)
    for x in (23.,37.):
        body-=c.cylinder(x,-42.4,-2,.2,1.05)
        badge+=c.cylinder(x,-42.4,-1.65,.12,.78)
    # Push from the right. The taper guides the pin through both upright tongues.
    pin=key_profile([(-29.,-23.4),(-27.,-24.5),(33.2,-24.5),(33.2,-19.5),(-27.,-19.5),(-29.,-20.6)],-31.4,3.2)
    pin-=b(15.3,27.,-31.5,-28.1,-21.45,-20.6)
    pin-=b(15.3,16.25,-31.5,-28.1,-21.45,-19.2)
    pin+=key_profile([(23.55,-19.65),(25.15,-18.85),(26.25,-18.85),(27.85,-19.65)],-31.4,3.2)
    pin+=neck([(-31.4,38.85,-22,12,10,2),(-26.6,38.85,-22,12,10,2)])
    return dict(pod=body,trim=trim,ring=ring,badge=badge,dock=saddle,lock=pin,lid=carrier,rear=rear)
parts_info=dict(pod=('01 Tall CRT monitor shell',Rot(X=180)),trim=('02 Recessed screen bezel',Rot(X=180)),
    ring=('03 Pink screen outline',Rot()),badge=('04 Orange chin badge',Rot(X=180)),dock=('05 Cable-tie dock',Rot(X=90)),
    lock=('06 Sliding latch',Rot(X=90)))
def export(parts):
    for tag,shape in parts.items():
        assert shape.is_valid and len(shape.solids())==1,(tag,len(shape.solids()))
        pose=c.PANEL if tag in ('dock','lock') else shell_pose
        export_stl(pose*shape,qa/'render'/(tag+'.stl'),tolerance=.05,angular_tolerance=.13)
        if tag not in parts_info:
            continue
        name,rot=parts_info[tag]
        export_brep(shape,qa/(tag+'.brep'))
        p=rot*shape
        bounds=p.bounding_box()
        p=Pos(-bounds.center().X,-bounds.center().Y,-bounds.min.Z)*p
        path=out/(name+'.stl')
        export_stl(p,path,tolerance=.035,angular_tolerance=.12)
        mesh=trimesh.load_mesh(path)
        assert mesh.is_volume and len(mesh.split(only_watertight=False))==1,tag
        print(tag,mesh.extents.round(1),flush=True)
    complete_kit(parts)
def complete_kit(parts):
    hardware={'Pi carrier':parts['lid'],'Rear speaker cup':parts['rear']}
    for h,title in [(3.,'Pi spacer - print four'),(1.,'Optional 1mm shim')]:
        hardware[title]=c.cylinder(0,0,0,h,3.2)-c.cylinder(0,0,-.5,h+.5,1.4)
    for title,s in hardware.items():
        bounds=s.bounding_box()
        path=out/(title+'.stl')
        export_stl(Pos(-bounds.center().X,-bounds.center().Y,-bounds.min.Z)*s,path,tolerance=.035,angular_tolerance=.12)
        assert trimesh.load_mesh(path).is_volume,title
    total=[(c.PANEL if name in ('dock','lock') else shell_pose)*shape for name,shape in parts.items()]
    height=max(p.bounding_box().max.Z for p in total)
    (qa/'dimensions.json').write_text(json.dumps(dict(height_mm=height,rise_mm=lift),indent=2))
if __name__=='__main__':
    export(build())
