"""Print the keyboard by itself. All assembly datums match the enclosed case, in mm."""
import importlib.util
from math import cos, radians, sin
from pathlib import Path
import sys

from build123d import Align, Cone, Plane, Pos, RectangleRounded, Rot, Vector, export_stl, extrude
import numpy as np
import trimesh
import landscape

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent
CHECKS = HERE / "checks" / "landscape"
ROOT = PROJECT / "outputs" / "Mona 3.5-inch retro case"
OUT = ROOT / "Keyboard base"
source = PROJECT / "work/mona-case/amp-revision/model.py"
spec = importlib.util.spec_from_file_location("enclosure", source)
case = importlib.util.module_from_spec(spec)
saved = sys.argv
sys.argv = [str(source), str(CHECKS)]
spec.loader.exec_module(case)
sys.argv = saved
OUT.mkdir(parents=True, exist_ok=True)

def overlap(a, b):
    return sum(s.volume for s in a.intersect(b))

def clear(label, a, b):
    v = overlap(a, b)
    assert v < .015, (label, v)

def print_file(name, shape, rotation=Rot(), folder=OUT):
    assert shape.is_valid and len(shape.solids()) == 1
    oriented = rotation * shape
    bounds = oriented.bounding_box()
    on_bed = Pos(-bounds.center().X, -bounds.center().Y, -bounds.min.Z) * oriented
    path = folder / (name + ".stl")
    export_stl(on_bed, path, tolerance=.04, angular_tolerance=.12)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume and len(mesh.split(only_watertight=False)) == 1
    assert abs(mesh.bounds[0, 2]) < .001
    bed_faces = (np.abs(mesh.triangles[:, :, 2]) < .008).all(axis=1)
    bed_area = mesh.area_faces[bed_faces].sum()
    print(name, 'print bounds', mesh.extents.round(2), 'contact mm2', round(bed_area), flush=True)
    assert bed_area > (10 if folder != OUT else 135)
    return mesh

shell, _, keys = case.make_base()
# Centre the micro-USB receptacle in a low side opening. The Pico can leave with the floor.
pico_left, pico_y, board_z = -74., 74., 8.5
port = Plane.YZ * Pos(pico_y, 11.1) * RectangleRounded(17., 10., 2.)
shell -= Pos(-81, 0, 0) * extrude(port, amount=12., dir=(1, 0, 0))
floor = case.rounded(case.CASE_W-1.2, case.BASE_D-1.2, 12.4, case.MID, case.BASE_D/2, 0, 2.8)
for x in case.FASTEN_X:
    for y in case.FASTEN_Y:
        floor -= case.cylinder(x, y, -1, 4, 1.45)
        floor -= Pos(x,y,0) * Cone(2.9,1.45,1.45,align=(Align.CENTER,Align.CENTER,Align.MIN))
for x in (pico_left+2, pico_left+51-2.4):
    for y in (pico_y-5.7, pico_y+5.7):
        floor += case.cylinder(x, y, 2.7, board_z, 2.25)
        floor -= case.cylinder(x, y, board_z-5., board_z+.2, .80)
# A low lacing bridge secures the harness to the removable floor.
bridge = case.box(-42., -32., 57., 62., 2.7, 7.2)
bridge -= case.box(-39.7, -34.3, 56., 63., 2.7, 5.4)
floor += bridge
shell = landscape.soften(case,shell)
clear('base halves', shell, floor)
board = case.box(pico_left,pico_left+51,pico_y-10.5,pico_y+10.5,board_z,board_z+1)
plug = case.box(-100.,pico_left-.4,pico_y-6.6,pico_y+6.6,7.5,14.7)
for part in (shell,floor):
    clear('Pico board', part, board)
    clear('USB cable plug and approach', part, plug)

# Compare the mating hardware and the key envelope with the actual parent upper shell.
pod, trim, lid, pi_holes = case.make_monitor()
pod,trim,ring,badge=landscape.add_ports_and_trim(case,pod,trim)
rear, lid = landscape.make_rear(case,lid)
upper = case.PANEL * pod
clear('existing monitor interface', shell, upper)
for x in (-30.,12.):
    for z in (-31.,-13.):
        shaft = case.PANEL * case.disk_y(x, z, -43.1, -40., 1.5)
        head_access = case.PANEL * case.disk_y(x, z, -83., -43.15, 2.95)
        clear('M3 shank', shell, shaft)
        clear('M3 head access from underside', shell, head_access)
        seat = case.PANEL * case.disk_y(x, z, -40.6,-40.05,3.0)
        assert overlap(shell, seat) > 8.
        boss = case.PANEL * case.disk_y(x, z, -39.95,-39.4,3.0)
        assert overlap(upper, boss) > 9.
wire = case.PANEL * case.box(-62.,-48.,-58.,-31.,-23.,-15.)
clear('neck wire passage', shell, wire)
clear('upper wire passage', upper, wire)

caps=[]
for x,y in keys:
    # Complete sweep of an 18.5 mm cap from bottomed-out skirt to key-up tip.
    cap = case.DECK * case.box(x-9.25,x+9.25,y-9.25,y+9.25,.25,18.)
    for part in [shell, upper] + caps:
        clear('keycap swept envelope', cap, part)
    caps.append(cap)
    # Body above and below the clip, plus solder tabs and bent wire leads below that.
    body = case.DECK * case.box(x-7.045,x+7.045,y-7.045,y+7.045,-5.6,1.)
    wire = case.DECK * case.box(x-7.3,x+7.3,y-7.3,y+7.3,-13.6,-5.6)
    for part in (shell,floor,board):
        clear('switch body',part,body)
        clear('solder/wire clearance',part,wire)

upper_parts=[case.PANEL*part for part in (pod,trim,lid,rear)]
landscape.verify_upper(case,clear,overlap,[shell,floor]+upper_parts,pi_holes)
accents=[case.PANEL*ring,case.PANEL*badge]
for i,accent in enumerate(accents):
    for part in upper_parts+accents[i+1:]:
        clear('separate filament detail',accent,part)
landscape.verify_ports(case,clear,[shell,floor]+upper_parts+accents)
for cap in caps:
    for part in upper_parts:
        clear('keycap travel relative to monitor',cap,part)
# Coupon replicates the wall, underside clip relief, and closest pair of keycaps.
coupon = case.rounded(23.,42.,2.,0.,0.,-2.8,0.)
for y in (-case.PITCH_Y/2,case.PITCH_Y/2):
    coupon -= case.box(-7.05,7.05,y-7.05,y+7.05,-4,1)
    coupon -= case.box(-8.65,8.65,y-8.65,y+8.65,-4,-1.5)
mesh = print_file("01 Keyboard shell", shell, Rot(X=165))
print_file("02 Removable floor", floor)
print_file("00 Two-switch fit test", coupon, Rot(X=180))

top_dir = ROOT / "Monitor and speaker"
top_dir.mkdir(exist_ok=True)
for name,part,orient in [('Monitor shell',pod,Rot(X=180)),('Screen trim',trim,Rot(X=180)),
                         ('Pi carrier',lid,Rot()),('Rear speaker cup',rear,Rot()),('Pink screen outline',ring,Rot(X=180)),('Orange badge',badge,Rot(X=180))]:
    print_file(name,part,orient,top_dir)
for h,name in [(3,'Pi spacer - print four'),(1,'Optional 1mm shim')]:
    spacer=case.cylinder(0,0,0,h,3.2)-case.cylinder(0,0,-1,h+1,1.4)
    print_file(name,spacer,Rot(),top_dir)

# Cross-sections through the actual exported deck check all eight openings and the ledges.
for level, size in ((.75,14.1),(1.9,17.3)):
    section = mesh.section(plane_normal=(0,0,1), plane_origin=(0,0,level))
    assert section is not None
    centres = []
    for curve in section.discrete:
        if np.allclose(np.ptp(curve[:,:2],axis=0), [size,size], atol=.04):
            centres.append((np.min(curve[:,:2],axis=0)+np.max(curve[:,:2],axis=0))/2)
    assert len(centres) == 8, (level, centres)
    centres = np.array(centres)
    for axis,expected in ((0,22.),(1,19.05)):
        assert np.allclose(np.diff(np.unique(centres[:,axis].round(2))),expected,atol=.02)
print('8 openings, 8 clip reliefs, 18.5 mm moving caps, 4 mating points, open harness, accessible Pico verified',flush=True)
for name, shape in list(zip(['shell','floor','pod','trim','lid','rear','pink-ring','orange-badge'],[shell,floor]+upper_parts+accents)):
    export_stl(shape, CHECKS/(name+'.stl'), tolerance=.06, angular_tolerance=.15)
