"""Slice the real joint as a small detachable test before committing to the housing."""
from pathlib import Path
from retro_housing import out,qa,head,c,parts_info
from build123d import Pos,Rot,import_brep,export_stl
import importlib.util,trimesh
# Keep this fixture open at the back so the tongues and key are visible during the first fit.
clip=c.box(-30.5,33.6,-35.81,-22.1,-31.,-13.)
socket=(head*import_brep(qa/'pod.brep')) & clip
# A partial plinth can split into isolated walls at a tab; the full-width upper band connects them.
assert len(socket.solids())==1 and socket.is_valid
piece=Rot(X=90)*socket
bounds=piece.bounding_box()
stl=qa/'Sample monitor foot.stl'
export_stl(Pos(-bounds.center().X,-bounds.center().Y,-bounds.min.Z)*piece,stl,tolerance=.035,angular_tolerance=.12)
assert trimesh.load_mesh(stl).is_volume
src=Path(__file__).resolve().parents[1]/'left-knob/slice.py'
spec=importlib.util.spec_from_file_location('keyboard_plate',src)
plate=importlib.util.module_from_spec(spec)
spec.loader.exec_module(plate)
plate.qa=qa;plate.out=out
plate.plate('Try the lift-off joint', [out/(parts_info['dock'][0]+'.stl'),stl,out/(parts_info['lock'][0]+'.stl')],'#E4D3B6',True)
