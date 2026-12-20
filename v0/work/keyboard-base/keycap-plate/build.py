"""Print meshes for Mona's eight labelled caps, in mm; faces sit on the bed."""
from pathlib import Path

import numpy as np
import trimesh
from build123d import (Align, Box, Cylinder, Plane, Polygon, Pos, RectangleRounded,
                       Rot, Text, extrude, loft, export_stl)

folder = Path(__file__).resolve().parent
folder.joinpath('parts').mkdir(exist_ok=True)
font = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
# Profile, skirt and cross socket follow the eight-key switch assembly model.
rings = [(4.78,17.7,17.7,1.55), (5.2,17.95,17.95,1.65),
         (7.4,17.85,17.85,1.7), (13.6,15.15,14.9,2.0),(14.15,14.5,14.25,2.0)]
def loft_rounded(levels):
    return loft([Pos(0,0,z)*RectangleRounded(w,h,r) for z,w,h,r in levels],ruled=True)
def cross(width,web):
    a,b=web/2,width/2
    return Polygon((-a,-b),(a,-b),(a,-a),(b,-a),(b,a),(a,a),(a,b),(-a,b),
                   (-a,a),(-b,a),(-b,-a),(-a,-a),align=None)

cap = loft_rounded(rings) - loft_rounded([(4.0,16.5,16.5,1.12),
                                          (4.86,16.2,16.2,1.1),(12.8,13.2,12.8,1.5)])
sleeve = Pos(0,0,6.545) * Cylinder(2.95,6.55,align=(Align.CENTER,Align.CENTER,Align.MIN))
socket = extrude(Pos(0,0,6.45)*cross(4.26,1.42),amount=4.25)
lead_in = loft([Pos(0,0,z)*cross(w,t) for z,w,t in [(6.48,4.66,1.82),(6.82,4.26,1.42)]],ruled=True)
cap += sleeve - socket - lead_in

arrow = Polygon((-.7,-3.7),(.7,-3.7),(.7,.65),(2.55,-1.2),(3.5,-.25),(0,3.4),
                (-3.5,-.25),(-2.55,-1.2),(-.7,.65),align=None)
rotations = {'Up':0,'Left':90,'Down':180,'Right':270}
keys = ('Back','Up','Undo','Talk','Left','Down','Right','Send')
for index,name in enumerate(keys,1):
    if name in rotations:
        marking = Rot(Z=rotations[name])*arrow
    else:
        marking = Text(name.upper(),font_size=3.65,font_path=font)
    # The marks are recessed and open to the bed. The .75 mm remaining ceiling
    # keeps every label mechanically separate from the stem recess below.
    cut = extrude(Pos(0,0,13.55)*marking,amount=.9)
    labelled = cap - cut
    assert labelled.is_valid and len(labelled.solids())==1
    path = folder/'parts'/f'{index:02d} {name}.stl'
    export_stl(Pos(0,0,14.15)*Rot(X=180)*labelled,path,tolerance=.02,angular_tolerance=.10)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume and len(mesh.split())==1
    assert np.allclose(mesh.extents,[17.95,17.95,9.37],atol=.03)
    section = mesh.section(plane_normal=(0,0,1),plane_origin=(0,0,6))
    loops = [p for p in section.discrete if np.allclose(np.ptp(p[:,:2],axis=0),4.26,atol=.02)]
    assert len(loops)==1
    print(path.name, 'verified', flush=True)
