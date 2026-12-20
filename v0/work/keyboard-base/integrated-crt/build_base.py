"""A single keyboard shell with a tapered cradle for the tall CRT housing, in mm."""
from pathlib import Path
import sys
from build123d import Pos, Rot, Plane, RectangleRounded, extrude, import_brep, export_brep, export_stl
import trimesh

here=Path(__file__).resolve().parent
keyboard=here.parent
sys.path.insert(0,str(keyboard/'retro-monitor'))
from retro_housing import c,neck,mounting_tongue,head,qa as monitor_qa,out as monitor_kit

sys.path.insert(0,str(keyboard/'left-knob'))
# Keep the desktop's CAD library cache; use readily available project sources for the redesign.
prior_cache=sys.pycache_prefix
sys.pycache_prefix='/tmp/mona-integrated-crt-pyc'
try:
    from build import keyboard_shell, floor_and_bosses, save, qa as previous_qa
finally:
    sys.pycache_prefix=prior_cache

qa=keyboard/'checks/integrated-crt'
out=monitor_kit.parent/'Mona - integrated CRT keyboard'
for directory in (out,qa):
    directory.mkdir(exist_ok=True)
base_name='01 Keyboard with integral monitor cradle'
latch_name='Orange sliding latch'
floor_name='02 Inset floor - no Pico posts'
def make_cradle():
    # The shoulder spreads from the upper foot into the rear keyboard deck.
    # Sections are normal to the 8-degree-back monitor insertion axis.
    shoulder=neck([(-55.,-10.,-23.,131.5,47.,7.5),
                   (-47.5,-10.,-23.,131.5,47.,7.5),
                   (-43.,-12.,-22.8,124.,43.,6.4),
                   (-36.1,-16.2,-22.2,113.,40.5,5.5),
                   (-33.,-17.,-22.,109.,39.8,5.2)])
    # The monitor foot grows from 98 x 31 to 101 x 34 at the bottom chamfer.
    # Enlarge each side by 0.45 mm. Flare the final 0.65 mm for easier entry.
    pocket=neck([(-35.8,-18.,-22.,98.9,31.9,3.45),
                 (-34.6,-18.,-22.,101.9,34.9,3.45),
                 (-33.65,-18.,-22.,101.9,34.9,3.45),
                 (-32.95,-18.,-22.,103.1,36.1,4.05),
                 (-31.,-18.,-22.,103.1,36.1,4.05)])
    shoulder-=pocket
    # Leave room to pinch the orange latch, including below its pull tab.
    thumb=extrude(Plane.YZ*Pos(-29.45,-22.)*RectangleRounded(14.1,16.,3.2),
                  amount=25,dir=(1,0,0))
    shoulder-=Pos(30.,0,0)*thumb
    # Keep the visible shoulder stiff and leave the hollows open underneath.
    # Separate walls carry each tongue down to the keyboard roof.
    for x,w in [(-35.,10.),(-3.,23.),(29.,6.)]:
        shoulder-=neck([(-59.,x,-22,w,23.,2.),(-40.,x,-22,w,23.,2.)])
    for x in (-23.,19.):
        shoulder+=mounting_tongue(x)
    return shoulder

def shell():
    floor,base=floor_and_bosses(keyboard_shell(monitor_screw_posts=False),
                                pico_posts=False,cable_tie_bridge=False)
    # Conform the shoulder to the outer deck skin to preserve the interior component space.
    deck_skin=c.side_prism(-80,62,[(48,35.48),(54,37.02),(62,28.6),(116,28.6),
                                   (116,75),(48,75)])
    shoulder=c.PANEL*make_cradle() & deck_skin
    # Open the lightweight underside pockets through the enclosure roof as well.
    for x,w in [(-35.,10.),(-3.,23.),(29.,6.)]:
        base-=c.PANEL*neck([(-64.,x,-22,w,23.,2.),(-39.98,x,-22,w,23.,2.)])
    base+=shoulder
    base-=c.PANEL*c.box(-64.5,-45.5,-70.,-33.,-26.,-12.)
    # Shallow moulding lines echo the two lines in the CRT chin.
    for z in (11.2,14.0):
        groove=Plane.XZ*Pos(-32.,z)*RectangleRounded(57.,1.25,.60)
        base-=Pos(0,-.5,0)*extrude(groove,amount=1.23,dir=(0,1,0))
    return base,floor

def export_fit_pair(base,upper):
    # Sample the actual tongue and its matching socket in their final printing orientations.
    upper=head*import_brep(monitor_qa/'pod.brep')
    lock=import_brep(monitor_qa/'lock.brep')
    save(latch_name,lock,Rot(X=90),out)
    crop=c.box(10.,34.,-40.,-22.25,-32.,-12.)
    low=(c.PANEL.inverse()*base) & crop
    high=upper & crop
    low_in_assembly=c.PANEL*low & c.box(-90.,70.,0.,84.,0.,70.)
    save('Sample keyboard cradle',low_in_assembly,Rot(X=-90),qa)
    save('Sample monitor socket',high,Rot(X=180),qa)

if __name__=='__main__':
    base,floor=shell()
    export_brep(floor,qa/'floor.brep')
    save(floor_name,floor,folder=out)
    export_brep(base,qa/'keyboard.brep')
    export_stl(base,qa/'keyboard-assembled.stl',tolerance=.04,angular_tolerance=.12)
    for name,w,h,r,bottom,top in [('glass',86.,57.,1.2,-2.3,-1.2),
                                     ('pixels',73.44,48.96,.8,-1.18,-1.08)]:
        proxy=c.rounded(w,h,r,c.LCD_X,c.LCD_Y,bottom,top)
        export_stl(c.PANEL*proxy,qa/(name+'.stl'),tolerance=.04,angular_tolerance=.12)
    save(base_name,base,Rot(X=-90),out)
    export_fit_pair(base,upper)

