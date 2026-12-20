"""Left-hand KY-040 keyboard for Mona. All coordinates and sizes are in mm."""
from pathlib import Path
import importlib.util
import sys
from math import cos, sin, radians, sqrt
import numpy as np
import trimesh
from build123d import (
    Align, Axis, Cone, Plane, Pos, Rot, Polygon, RectangleRounded, revolve,
    extrude, export_stl, export_brep, loft,
)

here = Path(__file__).resolve().parent
keyboard = here.parent
root = keyboard.parents[1]
out = root / 'outputs/Mona 3.5-inch retro case/Left knob - inset screw-on floor'
qa = keyboard / 'checks/left-knob-inset-floor'
out.mkdir(exist_ok=True)
qa.mkdir(exist_ok=True)
sys.path.insert(0, str(keyboard))
import encoder_mount as original_mount
from ky040_knob import KNOB_H, KNOB_R, grip_ring

spec = importlib.util.spec_from_file_location('mona', root/'work/mona-case/amp-revision/model.py')
c = importlib.util.module_from_spec(spec)
argv = sys.argv[:]
sys.argv = [str(spec.origin), str(qa)]
spec.loader.exec_module(c)
sys.argv = argv
box, cyl, rounded = c.box, c.cylinder, c.rounded
center_base = (Align.CENTER, Align.CENTER, Align.MIN)
board_face = -11.2
board_back = -12.8
encoder_holes = original_mount.HOLES
encoder_pilot = 1.80
# Both radial slits and the back relief end before the roof, leaving an
# integral spring cantilever anchored to the closed end of the grip.
finger_root = 13.45
finger_inner_radius = 4.42
finger_outer_radius = 5.42
flat_x = 2.05
pad_tip_x = -2.78
rim_width = 2.8
floor_gap = .55
floor_bottom = .75
floor_top = 3.40
head_seat = 3.90
shell_pilot = 2.60
tab_tip = 1.34
floor_xy = [(x,y) for x in (c.MID-c.CASE_W/2+9.5, c.MID+c.CASE_W/2-9.5)
            for y in (9.5, c.BASE_D-9.5)]
shaft_x = c.MID - c.CASE_W/2 + 11.55 + KNOB_R
shaft_y = 26.525
at = c.DECK * Pos(shaft_x, shaft_y, 0)


def supported_bore(x, y, lo, hi, diameter):
    # A tangent 45° pointed roof faces up when the shell stands on its back.
    # The entire circular screw envelope is retained.
    r = diameter/2
    t = r/sqrt(2)
    roof = Polygon((-t,-t),(0,-2*t),(t,-t),align=None)
    return cyl(x,y,lo,hi,r) + extrude(Pos(x,y,lo)*roof, amount=hi-lo)


def encoder_mount(shell, placement):
    shell = original_mount.mount(shell, placement)
    # Retain the working one-sided PCB pattern, with a separate load-bearing
    # seat under the opposite PCB edge. It clears the switch can and header.
    shell += placement * box(-8.55,-6.65,-8.2,8.8,board_face,-1.)
    for x,y in encoder_holes:
        shell -= placement * cyl(x,y,board_face-.1,original_mount.PILOT_END,encoder_pilot/2)
        shell -= placement * (Pos(x,y,board_face-.01)*Cone(1.23,encoder_pilot/2,.50,align=center_base))
    return shell


def spring_contact():
    # A ramp on the flexible wall biases the shaft against its drive flat.
    back = -3.70
    sections = [(6.48,-3.30),(7.90,pad_tip_x),(9.05,pad_tip_x),(11.45,-3.20)]
    return loft([Pos((back+tip)/2,0,z)*RectangleRounded(tip-back,1.65,.12)
                 for z,tip in sections],ruled=True)


def knob():
    # 6 mm shaft, measured 5.0 mm from flat to opposite arc. The flat takes
    # torque over 6 mm; the end stop establishes the resting skirt height.
    grip = loft([grip_ring(z,r) for z,r in [(0,9.05),(.8,KNOB_R),(KNOB_H-1.9,KNOB_R),(KNOB_H,8.15)]],ruled=True)
    grip -= cyl(0,0,-1,5.65,6.65)
    grip -= cyl(0,0,5.6,7.65,3.28)
    socket = cyl(0,0,7.6,14.10,3.13) & box(-4,flat_x,-4,4,7.55,14.15)
    # Sloping entry to the D-flat, to make hand assembly easier.
    mouth = Pos(0,0,7.55)*Cone(3.36,3.13,.68,align=center_base)
    taper = loft([Pos(x/2-2,0,z)*RectangleRounded(4+x,8,.1)
                  for z,x in [(7.54,2.77),(8.24,flat_x)]],ruled=True)
    grip -= socket + (mouth & taper)
    a, b = 146., 214.
    sector = Polygon((0,0), (9*cos(radians(a)),9*sin(radians(a))),
                     (-10,0),(9*cos(radians(b)),9*sin(radians(b))),align=None)
    relief = cyl(0,0,5.48,finger_root,finger_outer_radius) - cyl(0,0,5.40,finger_root+.1,finger_inner_radius)
    grip -= relief & extrude(Pos(0,0,5.40)*sector, amount=finger_root-5.3)
    for angle in (a,b):
        grip -= Rot(Z=angle)*box(2.8,5.43,-.43,.43,5.48,finger_root)
    grip += spring_contact()
    return grip


def footprint(inset, bottom, top):
    return rounded(c.CASE_W-2*inset,c.BASE_D-2*inset,13.-inset,
                   c.MID,c.BASE_D/2,bottom,top)


def sector(profile, angle):
    face = Plane.XZ * Polygon(*profile,align=None)
    return Rot(Z=-angle/2)*revolve(face,axis=Axis.Z,revolution_arc=angle)


def screw_retainer():
    # The leaf runs uphill from the pocket wall to the thread. The two open
    # sides and clearance above and below let it yield as the screw turns.
    leaf = [(3.72,3.72),(3.72,4.35),(1.52,5.75),(tab_tip,5.60),
            (tab_tip,5.36),(3.42,3.72)]
    return sector(leaf,36.)


def inset_floor(*, pico_posts, cable_tie_bridge=True):
    floor = footprint(rim_width+floor_gap,floor_bottom,floor_top)
    # An underside-only finger notch lifts the inset floor past the rim.
    floor -= rounded(14.,5.,2.,c.MID,c.BASE_D-rim_width-floor_gap,floor_bottom-.1,floor_top+.1)
    if pico_posts:
        for x in (-72.,-25.4):
            for y in (68.3,79.7):
                floor += cyl(x,y,floor_top-.1,8.5,2.25)
                floor -= cyl(x,y,3.5,8.7,.80)
    if cable_tie_bridge:
        bridge = box(-42.,-32.,57.,62.,floor_top-.1,7.2) - box(-39.7,-34.3,56.,63.,floor_top-.2,6.)
        floor += bridge
    tab = screw_retainer()
    window = sector([(.90,3.59),(3.44,3.59),(3.44,5.90),(.90,5.90)],66.)
    for x,y in floor_xy:
        floor += cyl(x,y,floor_top-.10,5.8,4.65)
        floor -= cyl(x,y,floor_bottom-.1,5.95,1.85)
        floor -= cyl(x,y,floor_bottom-.1,head_seat,3.35)
        floor -= Pos(x,y,floor_bottom-.01)*Cone(3.80,3.35,.45,align=center_base)
        for angle in (90.,270.):
            at_tab = Pos(x,y,0)*Rot(Z=angle)
            floor -= at_tab*window
            floor += at_tab*tab
    return floor


def floor_and_bosses(shell, *, pico_posts=True, cable_tie_bridge=True):
    skirt = footprint(0.,0.,5.8) - footprint(rim_width,-.1,5.9)
    shell += skirt
    for x,y in floor_xy:
        direction = -1 if x<c.MID else 1
        end = x + direction*7.3
        shell += box(min(x,end),max(x,end),y-2.45,y+2.45,5.8,12.)
        shell += cyl(x,y,5.8,12.,4.95)
        # An M3 screw forms threads in this chamfered through pilot.
        shell -= supported_bore(x,y,5.70,12.12,shell_pilot)
        shell -= Pos(x,y,5.79)*Cone(1.88,shell_pilot/2,.58,align=center_base)
    return inset_floor(pico_posts=pico_posts,cable_tie_bridge=cable_tie_bridge),shell


def save(name, part, orientation=Rot(), folder=out):
    assert part.is_valid and len(part.solids()) == 1, name
    placed = orientation*part
    b = placed.bounding_box()
    placed = Pos(-b.center().X,-b.center().Y,-b.min.Z)*placed
    path = folder/(name+'.stl')
    export_stl(placed, path, tolerance=.025, angular_tolerance=.12)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume and len(mesh.split(only_watertight=False))==1
    assert abs(mesh.bounds[0,2]) < .001
    bed = mesh.area_faces[(abs(mesh.triangles[:,:,2])<.008).all(axis=1)].sum()
    print(name, mesh.extents.round(2), 'contact mm2',round(bed),flush=True)
    return mesh


def keyboard_shell(*, monitor_screw_posts=True):
    import landscape
    shell,_,_ = c.make_base(row_offsets=(15.,11.),stock_floor_bosses=False,
                            monitor_screw_posts=monitor_screw_posts)
    port = Plane.YZ * Pos(74,11.1) * RectangleRounded(17,10,2)
    shell -= Pos(-81,0,0)*extrude(port,amount=12,dir=(1,0,0))
    shell = landscape.soften(c,shell,inset_width=95.,inset_offset=13.)
    shell = encoder_mount(shell,at)
    # Relieve the internal neck rib for the rearward plug and its downward
    # cable bend. The visible deck and the four monitor screw points stay solid.
    cable_relief = c.side_prism(-7.2,7.2,[(29.8,-9.2),(31.9,-9.3),(33.2,-11.4),
        (35.1,-15.),(39.3,-16.),(39.3,-20.8),(34.1,-20.1),(31.9,-17.1),(29.8,-13.2)])
    shell -= at*cable_relief
    return shell


if __name__ == '__main__':
    floor,shell = floor_and_bosses(keyboard_shell())
    grip = knob()
    for name,obj in [('shell',shell),('floor',floor),('grip',grip)]:
        export_brep(obj,qa/(name+'.brep'))
    export_stl(shell,qa/'shell-assembled.stl',tolerance=.04,angular_tolerance=.12)
    export_stl(floor,qa/'floor-assembled.stl',tolerance=.04,angular_tolerance=.12)
    save('01 Keyboard shell - rear edge down',shell,Rot(X=-90))
    save('02 Inset floor - screw retainers',floor)
    save('04 Spring-grip D knob',grip,Rot(X=180))

    fit_dir = qa/'fit_parts'
    fit_dir.mkdir(exist_ok=True)
    # Slice one real corner including the complete fastener and seam.
    corner = box(c.MID+c.CASE_W/2-20.,c.MID+c.CASE_W/2+1.,-1.,19.,-1.,19.)
    save('Test shell corner', shell & corner, Rot(X=-90), fit_dir)
    save('Test floor corner', floor & corner, folder=fit_dir)
