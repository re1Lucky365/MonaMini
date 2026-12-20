"""Mona Classic Four retrofit. Run with Python 3.12 and cadquery-ocp 8.
Usage: python screen_and_cover.py <export folder> [carrier|cover|all]
Assembly X is positive to the viewer's right when looking at the display.
All dimensions in mm. The USB-up B source has its own assembly origin.
"""
from pathlib import Path
import math
import sys

from OCP.gp import gp_Ax1, gp_Pnt, gp_Vec, gp_Trsf, gp_Dir
from OCP.STEPControl import STEPControl_Reader, STEPControl_Writer, STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon,
                                BRepBuilderAPI_Transform)
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeBox
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Common, BRepAlgoAPI_Fuse
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.StlAPI import StlAPI_Writer
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Compound

ROOT = Path(__file__).resolve().parents[3] / 'outputs/Mona - Current'
TILT = ROOT.resolve().parents[1]
CARRIER = '01 Mona - LCD 1 mm right - carrier B'
COVER = '02 Mona - closed lower edge - OUTSIDE UP'
INSERTS = '03 Mona - optional lower edge inserts'
X, Y = -9.5, 6.0
POSTS = [(x,y) for x in (-28.,30.) for y in (-18.1,30.9)]
SHIFT = 1.0
OFFSET = (-3.92, 2.82, 0.)  # USB up B STEP to Classic Four
EXTERIOR = -83.55

def step(p):
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(p.resolve())) == IFSelect_RetDone
    reader.TransferRoots()
    return reader.OneShape()

def volume(obj):
    prop = GProp_GProps()
    BRepGProp.VolumeProperties_s(obj,prop)
    return prop.Mass()

def bounds(obj):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(obj,box,False,False)
    return tuple(round(x,5) for p in (box.CornerMin(),box.CornerMax()) for x in (p.X(),p.Y(),p.Z()))

def move(obj,x=0,y=0,z=0,flip=False):
    t = gp_Trsf()
    if flip:
        t.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(0,1,0)),math.pi)
    t.SetTranslationPart(gp_Vec(x,y,z))
    return BRepBuilderAPI_Transform(obj,t,True).Shape()

def cylinder(x,y,r,z0,z1):
    return move(BRepPrimAPI_MakeCylinder(r,z1-z0).Shape(),x,y,z0)

def box(x0,y0,z0,x1,y1,z1):
    return BRepPrimAPI_MakeBox(gp_Pnt(x0,y0,z0),gp_Pnt(x1,y1,z1)).Shape()

def prism(points,direction):
    wire = BRepBuilderAPI_MakePolygon()
    for p in points:
        wire.Add(gp_Pnt(*p))
    wire.Close()
    face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    return BRepPrimAPI_MakePrism(face,gp_Vec(*direction)).Shape()

def join(a,b,op=BRepAlgoAPI_Fuse):
    result = op(a,b)
    assert result.IsDone()
    return result.Shape()

def clean(obj):
    unify=ShapeUpgrade_UnifySameDomain(obj,True,True,False)
    unify.Build()
    return unify.Shape()

def check(obj,count=1):
    assert BRepCheck_Analyzer(obj).IsValid()
    ex=TopExp_Explorer(obj,TopAbs_SOLID)
    n=0
    while ex.More():
        n+=1
        ex.Next()
    assert n==count,n

def compound(objs):
    b=BRep_Builder()
    c=TopoDS_Compound()
    b.MakeCompound(c)
    for o in objs:
        b.Add(c,o)
    return c

def export(obj,printable,name,dest,parts=1):
    check(obj,parts)
    print(name,bounds(obj),round(volume(obj),3),flush=True)
    writer=STEPControl_Writer()
    writer.Transfer(obj,STEPControl_AsIs)
    assert writer.Write(str(dest/(name+'.step')))==IFSelect_RetDone
    assert abs(bounds(printable)[2])<.0001
    mesh=BRepMesh_IncrementalMesh(printable,.006 if name==CARRIER else .021,False,.085,True)
    assert mesh.IsDone()
    stl=StlAPI_Writer()
    stl.ASCIIMode=False
    assert stl.Write(printable,str(dest/(name+'.stl')))

def carrier(dest):
    old=step(TILT/'CAD/01 Pi carrier - USB up B.step')
    assert bounds(old)==(-50.5,-34.5,-30.7,42.,46.5,-21.2)
    obj=old
    for x,y in POSTS:
        # Include the entire blind, helical B bore. Rebuild the flat deck
        # around the old seat, then reinsert the original solid 1 mm right.
        def bore(u):
            return cylinder(u,y,3.55,-30.1,-20.6)
        post=join(old,bore(x),BRepAlgoAPI_Common)
        check(post)
        obj=join(obj,bore(x),BRepAlgoAPI_Cut)
        obj=join(obj,cylinder(x,y,3.55,-30.1,-28.3))
        obj=join(obj,bore(x+SHIFT),BRepAlgoAPI_Cut)
        obj=join(obj,move(post,SHIFT))
        print('moved post',x,y,'to',x+SHIFT,y,flush=True)
    obj=clean(obj)
    assert bounds(old)==bounds(obj)
    assert abs(volume(obj)-volume(old))<.02
    export(obj,move(obj,4.25,-6.,30.7),CARRIER,dest)

def blank_panel():
    # Restore the 0.30 mm chamfer across the former power exit.
    old=step(ROOT/'CAD/01 Four screw daisy back.step')
    fill=prism([(-26.5,y,z) for y,z in
        [(-48.25,-83.55),(-48.55,-83.25),(-48.55,-80.05),(-38,-80.05),(-38,-83.55)]], (8,0,0))
    panel=clean(join(old,fill))
    assert abs(volume(panel)-39805.215)<.02
    return panel

def lip(sign,loose):
    # The openings run from |x|=12 to 44 and terminate at y=-58.65.
    # Only the last 2.1 mm of the rear edge gets a face. Keep the pathways
    # open for loading and let wires turn down on the inside of that face.
    top=-54.55 if loose else -53.5
    pts=[(12.40,top),(43.60,top),(43.60,-57.95),(43.30,-58.25)]
    if sign<0:
        # The original shell has a deeper floor cut on the harness side.
        pts += [(27.15,-58.25),(27.15,-60.55),(26.85,-60.85),
                (12.85,-60.85),(12.55,-60.55),(12.55,-58.25)]
    pts += [(12.40,-58.25)]
    return prism([(X+sign*u,Y+v,EXTERIOR) for u,v in pts], (0,0,2.10))

def cover(dest):
    obj=blank_panel()
    for sign in (-1,1):
        obj=join(obj,lip(sign,False))
    obj=clean(obj)
    export(obj,move(obj,X,-Y+3.15,-73.3,True),COVER,dest)
    pieces=[lip(s,True) for s in (1,-1)]
    plate=compound([move(p,X+28*s,-Y+56.85+5*s,-81.45,True)
                    for p,s in zip(pieces,(1,-1))])
    export(compound(pieces),plate,INSERTS,dest,2)

if __name__=='__main__':
    folder=Path(sys.argv[1]).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    mode=sys.argv[2] if len(sys.argv)>2 else 'all'
    if mode in ('cover','all'):
        cover(folder)
    if mode in ('carrier','all'):
        carrier(folder)
