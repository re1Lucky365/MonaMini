"""Build the 3.5-inch KY-040 shell with equal visible margins, in mm."""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from build123d import Plane, Pos, RectangleRounded, Rot, export_brep, export_stl, extrude
import encoder_mount as mounting
import landscape
import ky040_knob as dial

here = Path(__file__).resolve().parent
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location("mona_case", here.parent/"mona-case/amp-revision/model.py")
case = importlib.util.module_from_spec(spec)
spec.loader.exec_module(case)

shell, _, keys = case.make_base(row_offsets=(-11., -15.))
usb = Plane.YZ * Pos(74., 11.1) * RectangleRounded(17., 10., 2.)
shell -= Pos(-81, 0, 0) * extrude(usb, amount=12., dir=(1, 0, 0))
shell = landscape.soften(case, shell, inset_width=95., inset_offset=-13.)

# Match the visible skirt of the 1u cap in the product render; reserve the
# larger 18.5 mm allowance separately when checking motion and hand clearance.
cap = trimesh.load_mesh(here.parent/'mona-case/amp-revision/production/display-model/key-5.stl')
cap_width = float(cap.extents[0])
left_edge = case.MID - case.CASE_W/2
right_edge = case.MID + case.CASE_W/2
left_margin = min(x for x,y in keys) - cap_width/2 - left_edge
shaft_x = right_edge - left_margin - dial.KNOB_R
shaft_y = sum(set(y for x,y in keys))/2
at = case.DECK * Pos(shaft_x, shaft_y, 0)
shell = mounting.mount(shell, at)
assert shell.is_valid and len(shell.solids()) == 1
export_brep(shell, out/'shell.brep')
export_stl(shell, out/'shell-assembled.stl', tolerance=.04, angular_tolerance=.12)
oriented = Rot(X=165)*shell
bounds = oriented.bounding_box()
on_bed = Pos(-bounds.center().X, -bounds.center().Y, -bounds.min.Z)*oriented
file = out/'01 Staggered keyboard shell.stl'
export_stl(on_bed, file, tolerance=.04, angular_tolerance=.12)
mesh = trimesh.load_mesh(file)
assert mesh.is_volume and len(mesh.split(only_watertight=False)) == 1
# Recover actual relief and clip openings plus both mounting pilots from the exported STL.
for z, width in [(.75,14.1),(1.9,17.3)]:
    section = mesh.section(plane_normal=[0,0,1], plane_origin=[0,0,z])
    paths = section.discrete
    centres = sorted([(p[:,:2].min(0)+p[:,:2].max(0))/2 for p in paths
                      if np.allclose(np.ptp(p[:,:2],axis=0),width,atol=.025)], key=lambda v:v[0])
    assert len(centres) == 8
    assert np.allclose([v[0] for v in centres],sorted(x-case.MID for x,y in keys),atol=.025)
# In the saved orientation the face lies on the print bed. Extract the dial
# region directly from the exported triangles, including the roofs over the pilots.
def dial_contours(depth):
    section = mesh.section(plane_normal=(0,0,1), plane_origin=(0,0,depth))
    found = []
    for path in section.discrete:
        points = path[:, :2]
        mid = (points.min(0) + points.max(0)) / 2
        if abs(mid[0] - (shaft_x - case.MID)) < 13 and np.ptp(points[:,0]) < 35:
            found.append((mid, np.ptp(points, axis=0)))
    return found

for depth, diameter in ((.40, 13.10), (1.35, mounting.BARREL_HOLE_D)):
    contours = dial_contours(depth)
    assert len(contours) == 1 and np.allclose(contours[0][1], diameter, atol=.04), contours
    assert abs(contours[0][0][0] - (shaft_x - case.MID)) < .03
shaft_print_y = dial_contours(.40)[0][0][1]
expected = [(shaft_x-case.MID+x, shaft_print_y-y) for x,y in mounting.HOLES]
for depth, count in ((4.7, 0), (7, 2), (10.8, 2)):
    pilots = [mid for mid, spans in dial_contours(depth)
              if np.allclose(spans, mounting.PILOT_D, atol=.035)]
    assert len(pilots) == count
    if count:
        assert all(any(np.allclose(point, target, atol=.04) for point in pilots)
                   for target in expected)

# The small optional coupon uses the same solid features and print orientation.
coupon = case.rounded(26., 32., 2., 2., 1.5, -2.8, 0.)
coupon = mounting.mount(coupon, Pos(0,0,0))
assert coupon.is_valid and len(coupon.solids()) == 1
test_file = out/'02 Encoder mount fit test.stl'
export_stl(Rot(X=180)*coupon, test_file, tolerance=.025, angular_tolerance=.10)
test_mesh = trimesh.load_mesh(test_file)
assert test_mesh.is_volume and len(test_mesh.split(only_watertight=False)) == 1
gap = shaft_x - dial.KNOB_R - max(x for x,y in keys) - 18.5/2
layout = dict(shaft_x=shaft_x, shaft_y=shaft_y, board_holes_relative_to_shaft=mounting.HOLES,
              left_margin=left_margin, right_margin=right_edge-shaft_x-dial.KNOB_R,
              min_horizontal_cap_gap=gap)
(out/'layout.json').write_text(json.dumps(layout,indent=2))
print(layout, flush=True)
