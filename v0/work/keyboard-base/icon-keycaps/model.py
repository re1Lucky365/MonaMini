"""Engrave the eight 1u keycaps and validate the fit-critical sections."""
import math
import sys
from pathlib import Path
import numpy as np
import trimesh
from shapely.geometry import LineString, Polygon as Poly, GeometryCollection
from shapely.affinity import rotate
from shapely.ops import unary_union
from build123d import Face, Wire, Pos, extrude, export_stl
from profile import cap

def stroke(points,width=1.08):
    return LineString(points).buffer(width/2,quad_segs=6)

def arc(cx,cy,r,start,end):
    return [(cx+r*math.cos(t),cy+r*math.sin(t)) for t in
            np.linspace(math.radians(start),math.radians(end),24)]

arrow=Poly([(-.7,-3.7),(.7,-3.7),(.7,.65),(2.55,-1.2),(3.5,-.25),(0,3.4),
            (-3.5,-.25),(-2.55,-1.2),(-.7,.65)])
# A solid left-pointing triangle distinguishes Back from the stemmed Left arrow.
back=Poly([(-4.15,0),(2.75,-3.55),(2.75,3.55)])
undo=unary_union([stroke([(-2.62,1.35),(.45,1.35)]+arc(.45,-1.0,2.35,90,-65)[1:]), 
                  Poly([(-3.85,1.35),(-1.0,3.8),(-1.0,-1.05)])])
mic=unary_union([stroke([(0,.1),(0,2.25)],2.9),
                 stroke([(-2.8,.6),(-2.8,-.05)]+arc(0,-.05,2.8,180,360)[1:]+[(2.8,.6)]),
                 stroke([(0,-2.75),(0,-4.25)]),stroke([(-1.6,-4.25),(1.6,-4.25)])])
# An Enter/return arrow: a downstroke on the right, then a left-pointing head.
send=unary_union([
    stroke([(3.05,3.50),(3.05,-.52)]+arc(2.35,-.52,.70,0,-90)[1:]+[(-3.4,-1.22)],1.22),
    stroke([(-1.30,.88),(-3.4,-1.22),(-1.30,-3.32)],1.22)])
icons={'Back':back,'Up':arrow,'Undo':undo,'Talk':mic,'Left':rotate(arrow,90,origin=(0,0)),
       'Down':rotate(arrow,180,origin=(0,0)),'Right':rotate(arrow,270,origin=(0,0)),'Send':send}
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
for index,(name,mark) in enumerate(icons.items(),1):
    regions=mark.geoms if mark.geom_type=='MultiPolygon' else [mark]
    model=cap
    for region in regions:
        assert region.is_valid and not region.is_empty
        def wire(ring):
            return Wire.make_polygon([(x,y,13.55) for x,y in list(ring.coords)[:-1]],close=True)
        pocket=Face(wire(region.exterior),[wire(hole) for hole in region.interiors])
        model=model-extrude(pocket,amount=.9,dir=(0,0,1))
    assert model.is_valid and len(model.solids())==1
    path=out/f'{index:02d} {name}.stl'
    export_stl(Pos(0,0,-4.78)*model,path,tolerance=.015,angular_tolerance=.09)
    mesh=trimesh.load_mesh(path)
    assert mesh.is_volume and len(mesh.split())==1
    assert np.allclose(mesh.extents,[17.95,17.95,9.37],atol=.02)
    socket=mesh.section(plane_normal=[0,0,1],plane_origin=[0,0,3])
    assert any(np.allclose(np.ptp(line[:,:2],axis=0),4.26,atol=.02) for line in socket.discrete)
    # Just below the face, each internal contour must be part of the intended icon.
    face=mesh.section(plane_normal=[0,0,1],plane_origin=[0,0,9.15])
    outlines=sorted([Poly(line[:,:2]) for line in face.discrete],key=lambda p:p.area,reverse=True)
    etched=GeometryCollection()
    for ring in outlines[1:]:
        etched=etched.symmetric_difference(ring)
    assert mark.symmetric_difference(etched).area < .09, name
    print(name, 'verified',flush=True)
