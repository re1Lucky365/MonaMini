"""Tiny dry fit with the same upright bore axes and raft contact as the shell."""
from build import *
from pathlib import Path
import shutil,subprocess
# The blank base face checks raft release. Round tower is the short carrier
# boss. The long rectangular tower represents the back cover attachment.
baseplate=rr(0,0,0,1.8,35.,15.,3.)
roundpost=cy(-8,0,1.7,6.45,4.5)
rearpost=box(3.4,12.6,-2.85,2.85,1.7,15.85)
block=baseplate.fuse(roundpost,rearpost).cut(cy(-8,0,1.8,6.6,mount_bore/2),cy(8,0,3.35,16.,mount_bore/2)).clean()
# Loose tabs are meant to be separated from the same raft after printing.
tab=rr(-8,18,0,2.4,12.,12.,2.)-cy(-8,18,-.2,3.,mount_bore/2)
counter=rr(8,18,0,4.75,12.,12.,2.)-cy(8,18,-.2,5.,mount_bore/2)-cy(8,18,1.5,5.,3.15)
specimen=Compound(children=[block,tab,counter])
assert specimen.is_valid and len(specimen.solids())==3
filename='00 Fit - raft and M3 screws'
stl=out/'Print'/(filename+'.stl')
export_stl(specimen,stl,tolerance=.025,angular_tolerance=.085)
mesh=trimesh.load_mesh(stl)
assert mesh.is_volume and len(mesh.split(only_watertight=False))==3
scratch=tmp/'sample'; (scratch/'qa/02').mkdir(parents=True,exist_ok=True)
(scratch/'Print').mkdir(exist_ok=True)
shutil.copyfile(tmp/'qa/02/process.json',scratch/'qa/02/process.json')
shutil.copyfile(stl,scratch/'Print'/'02 test.stl')
subprocess.run([sys.executable,'finish.py',str(scratch),'180'],check=True,env=dict(os.environ,kit=str(scratch),MONA_SAMPLE='1'))
shutil.copyfile(scratch/'finish/180/checked.3mf',out/'Print'/(filename+'.3mf'))
