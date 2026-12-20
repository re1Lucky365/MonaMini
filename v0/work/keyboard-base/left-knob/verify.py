"""Verify assembled hardware, protected bearing areas, and controls in CAD."""
from build123d import Pos, Rot, export_stl, import_brep
import numpy as np
from build import (at,c,qa,box,cyl,floor_xy,encoder_holes,encoder_pilot,original_mount,
                   flat_x,pad_tip_x,finger_root,spring_contact,out,shaft_x,shaft_y,
                   footprint,rim_width,floor_gap,floor_bottom,head_seat,shell_pilot,screw_retainer)
import trimesh

def volume(shape):
    if shape is None:
        return 0.
    return sum(v.volume for v in shape.solids())
def clear(label,a,b):
    common=volume(a.intersect(b))
    assert common<.012,(label,round(common,3))
def engages(label,a,b,min_volume):
    assert volume(a.intersect(b))>min_volume,label
shell,floor,knob=[import_brep(qa/(name+'.brep')) for name in ('shell','floor','grip')]
board=box(-8.9,11.15,-11.1,16.9,-12.8,-11.2)
assert np.allclose(encoder_holes,((8.4,-5.2),(8.4,8.6)))
assert np.isclose(encoder_holes[1][1]-encoder_holes[0][1],13.8)
for x,y in encoder_holes:
    board -= cyl(x,y,-13,-11,1.10)
can=box(-6.2,6.2,-6.2,6.2,-11.2,-4.305)
header=box(-7.3,7.3,12.5,17.8,-11.2,-8.5)
jumper=box(-7.3,7.3,17.8,30.5,-12.7,-8.5)
bend=Pos(0,0,-2.2)*c.side_prism(-6,6,[(30.45,-8.1),(31.1,-8.4),(32,-10.1),(34,-14),(35,-14.6),(38,-15.1),(38,-17.4),(35,-17.),(33,-16.3),(31.2,-12.1),(30.45,-10.3)])
pico=box(-74,-23,63.5,84.5,8.5,9.5)
usb=box(-100,-74.4,67.4,80.6,7.5,14.7)
clear('floor alignment',floor,shell)
for name,item in [('module',board),('can',can),('header',header),('plug',jumper),('rearward lead',bend),
                  ('bushing',cyl(0,0,-4.305,2.7,3.5))]:
    for title,ob in [('housing',shell),('floor',floor),('Pico',pico)]:
        clear(name+' to '+title,at*item,ob)
for item in (shell,floor):
    clear('USB cable approach',item,usb)
    clear('Pico',item,pico)
engages('support on opposite PCB edge',shell,at*box(-8.3,-6.9,-7.,7.,-11.2,-11.05),2.)
for x,y in encoder_holes:
    seat=cyl(x,y,-11.2,-10.95,2.2)-cyl(x,y,-11.3,-10.85,1.4)
    engages('PCB has a load-bearing seat around each screw',shell,at*seat,1.4)
    washer=cyl(x,y,-13.2,-12.8,2.4)-cyl(x,y,-13.3,-12.7,1.09)
    head=cyl(x,y,-15.2,-13.2,1.95)
    shank=cyl(x,y,-13.2,-11.2,1.)
    pilot=cyl(x,y,-11.21,original_mount.PILOT_END-.01,encoder_pilot/2-.01)
    stop=cyl(x,y,original_mount.PILOT_END+.03,original_mount.PILOT_END+.53,.85)
    engages('blind screw stop below deck',shell,at*stop,1.)
    for label,solid in [('washer',washer),('head',head),('PCB passage',shank),('pilot',pilot)]:
        for obs in (shell,floor,pico,at*board,at*can,at*header):
            clear('M2 '+label,obs,at*solid)
    clear('M2 driver from below',shell,at*cyl(x,y,-50,-15.2,2.5))
    assert -13.2+6 < original_mount.PILOT_END
# Check the material around the entire outside edge, the removable floor
# envelope, and its straight removal path rather than a single side view.
rim = footprint(.02,.02,5.76) - footprint(rim_width-.02,0.,5.79)
assert abs(volume(shell.intersect(rim)) - rim.volume) < .02
assert volume(floor.cut(footprint(rim_width+floor_gap-.01,-1.,10.))) < .001
assert np.isclose(floor.bounding_box().min.Z,floor_bottom,atol=.001)
clear('floor outline clears shell opening for the full insertion depth',
      shell,footprint(rim_width+floor_gap,0.,5.79))
for travel in (1.,3.,5.,8.6):
    clear('floor removal travel',shell,Pos(0,0,-travel)*floor)
    clear('Pico removal travel',shell,Pos(0,0,-travel)*pico)
for x,y in floor_xy:
    shank=cyl(x,y,head_seat,head_seat+10.,1.50)
    head=cyl(x,y,head_seat-3.,head_seat,2.75)
    clear('recessed socket head',floor,head)
    assert head.bounding_box().min.Z > floor_bottom
    for item in [floor,shell]:
        clear('2.6 mm screw core passes',item,cyl(x,y,head_seat,head_seat+10.,1.29))
    leaves = [Pos(x,y,0)*Rot(Z=a)*screw_retainer() for a in (90.,270.)]
    for leaf in leaves:
        engages('screw engages floor retainer',leaf,shank,.01)
    clear('no other floor interference with shank',floor.cut(*leaves),shank)
    for z in (6.48,8.5,11.77):
        engages('thread engages shell plastic',shell,cyl(x,y,z,z+.2,1.50),.20)
    clear('screw tip beyond post',shell,cyl(x,y,12.01,head_seat+10.,1.50))
    clear('screw avoids Pico',pico,shank)
    for key_y,dx in ((17.,15.),(36.05,11.)):
        for col in (-1.5,-.5,.5,1.5):
            key_x=c.MID+dx+col*c.PITCH_X
            leads=c.DECK*box(key_x-7.3,key_x+7.3,key_y-7.3,key_y+7.3,-13.6,-5.6)
            clear('screw end to switch leads',shank,leads)
for name,item in [('PCB insertion',box(-8.9,11.15,-11.1,16.9,-50,-11.2)),
                  ('encoder insertion',box(-6.2,6.2,-6.2,6.2,-50,-4.305)),
                  ('connector insertion',box(-7.3,7.3,12.5,17.8,-50,-8.5))]:
    clear(name,at*item,shell)
angle=c.DECK
pod,trim,lid,_=c.make_monitor()
from landscape import add_ports_and_trim, make_rear
pod,trim,ring,badge=add_ports_and_trim(c,pod,trim)
rear,lid=make_rear(c,lid)
render = qa/'render'
render.mkdir(exist_ok=True)
for name,part in [('pod',pod),('trim',trim),('lid',lid),('rear',rear),('pink-ring',ring),('orange-badge',badge)]:
    export_stl(c.PANEL*part,render/(name+'.stl'),tolerance=.06,angular_tolerance=.15)
    clear('existing upper case',shell,c.PANEL*part)
    clear('knob to monitor',at*Pos(0,0,1.65)*knob,c.PANEL*part)
for y,dx in ((17.,15.),(36.05,11.)):
    for col in (-1.5,-.5,.5,1.5):
        x=c.MID+dx+col*c.PITCH_X
        cap=angle*box(x-9.25,x+9.25,y-9.25,y+9.25,.25,18)
        switch=angle*box(x-7.045,x+7.045,y-7.045,y+7.045,-5.6,1)
        leads=angle*box(x-7.3,x+7.3,y-7.3,y+7.3,-13.6,-5.6)
        for ob in [shell,at*board,at*header,at*jumper]:
            for part in [cap,switch,leads]: clear('key travel, leads or clip',ob,part)
        for gap in (.75,1.65): clear('knob to moving keys',cap,at*Pos(0,0,gap)*knob)
shaft=cyl(0,0,7.6,14.099,3.) & box(-4,2,-4,4,7.5,14.11)
# Positive interference is intentional only on the spring. Check both the
# seated and entering shaft, with the flat taking torque once fully seated.
pad=spring_contact()
clear('shaft clears all rigid socket walls',knob-pad,shaft)
engages('shaft biases spring contact',pad,shaft,.25)
assert np.isclose(flat_x-pad_tip_x,4.83)
gap_probe=box(-5.30,-4.50,-.2,.2,7.5,12.8)
clear('free travel behind spring',knob,gap_probe)
engages('spring joined to roof',knob,box(-4.25,-3.55,-.40,.40,finger_root+.10,14.0),.20)
engages('D-flat transmits torque without a screw',knob-pad,Rot(Z=90)*shaft,5)
for gap in (.75,1.65):
    clear('push travel and deck',shell,at*Pos(0,0,gap)*knob)
    clear('barrel nut skirt',cyl(0,0,-.75,2.35,6.25),Pos(0,0,gap)*knob)
for path in out.glob('*.stl'):
    mesh=trimesh.load_mesh(path)
    assert mesh.is_volume and len(mesh.split())==1,path
print('PASS original 13.8 mm M2 encoder pattern, blind bosses, opposite seat, continuous outer rim, recessed floor removal, four direct M3 pilots and eight retaining tabs, spring preload and relief, D-flat drive, push travel, and assembled clearances.')
