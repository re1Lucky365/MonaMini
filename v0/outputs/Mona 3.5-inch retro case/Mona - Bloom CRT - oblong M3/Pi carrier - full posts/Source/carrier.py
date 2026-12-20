"""Print a single-piece carrier. Run python carrier.py B with build123d 0.14.0 and trimesh installed. Outputs go in Rebuild.""" 
from build123d import *
from pathlib import Path
from math import sqrt
import sys, trimesh
out=Path(__file__).resolve().parent/'Rebuild'
tmp=out
for folder in (tmp/'data',out/'CAD',out/'Print'):folder.mkdir(parents=True,exist_ok=True)
X,Y=-9.5,6.
DX,DY,DZ=X+4.5,Y+.4,4.
fasteners=[(x,y) for x in (X-46,X+46) for y in (Y-35,Y+35)]
fasteners[0]=(-38.5,-29.5)  # Leave the full original harness channel open.
pi_holes=[(x+DX,y+DY) for x in (-23.,35.) for y in (-24.5,24.5)]
def cy(x,y,z0,z1,r):
    return Pos(x,y,z0)*Cylinder(r,z1-z0,align=(Align.CENTER,Align.CENTER,Align.MIN))
def cone(x,y,z0,z1,r0,r1):
    return Pos(x,y,z0)*Cone(r0,r1,z1-z0,align=(Align.CENTER,Align.CENTER,Align.MIN))
def rr(x,y,z0,z1,w,h,r):
    return extrude(Pos(x,y,z0)*RectangleRounded(w,h,r), amount=z1-z0)
def slot(x,y,z0,z1,w,h,ang=0):
    return extrude(Pos(x,y,z0)*SlotOverall(w,h,rotation=ang),amount=z1-z0)
post_diameter = 6.4
deck_z, board_z, pilot_z = -28.3, -21.2, -29.3
fit_offsets = {'A':.06, 'B':.12, 'C':.18}
def post_thread(key):
    # Copy the coupon's 0.45 mm pitch and flank offsets, extending the helix
    # from the entry plane into the blind bore. Use identical crest truncation.
    pitch = .45
    r_high = 1.25+fit_offsets[key]
    r_low = r_high-5*sqrt(3)*pitch/16
    r0 = r_low-.045
    h = pitch/16
    b = h+(r_high-r0)/sqrt(3)
    start = board_z-4.08-.62-7*pitch
    path=Helix(pitch,19*pitch,r_high,center=(0,0,start))
    section=Plane.XZ*Polygon((r0,start-b),(r_high,start-h),(r_high,start+h),(r0,start+b),align=None)
    groove=sweep(section,path=path,is_frenet=True)
    core=cy(0,0,pilot_z,board_z+1.5,r_low)
    lead=cone(0,0,board_z-.57,board_z+.08,r_low-.05,1.75)
    tool=core.fuse(groove,lead)
    assert tool.is_valid and len(tool.solids())==1
    return tool

def make_carrier(key='B'):
    # The rear side is flat for printing. The amps stay inside the keyboard.
    s=rr(X,Y,-30.7,-28.3,103,81,5.0)
    for x,y in pi_holes:
        s+=cy(x,y,deck_z-.15,board_z,post_diameter/2)
    for x,y in fasteners:s-=cy(x,y,-31.5,-27.5,1.50)
    for x in (X-10.,X+10.):
        for sy in (-1,1):
            s-=rr(x,Y+sy*17.5,-32,-28,9.,7.,2.)
    for x in (X-31,X-25.8,X+25.8,X+31):
        s-=slot(x,Y,-32,-28,29,2.8,90)
    for sy in (-1,1):
        for x in (X-14,X,X+14):
            s-=slot(x,Y+sy*31.5,-32,-28,11.,3.2)
    tool=post_thread(key)
    return s.cut(*[Pos(x,y,0)*tool for x,y in pi_holes]).clean()
def save(name,s,printable=None,rot=Rot()):
    assert s.is_valid and len(s.solids())==1,(name,len(s.solids()),s.is_valid)
    export_brep(s,tmp/'data'/(name+'.brep'))
    print(name,'volume',round(s.volume),'mm3',s.bounding_box().size,flush=True)
    if printable:
        original=s
        s=rot*s
        bounds=s.bounding_box()
        oriented=Pos(-bounds.center().X,-bounds.center().Y,-bounds.min.Z)*s
        path=out/'Print'/(printable+'.stl')
        export_stl(oriented,path,tolerance=.006 if name.startswith("carrier") else .025,angular_tolerance=.085)
        mesh=trimesh.load_mesh(path)
        assert mesh.is_volume and len(mesh.split(only_watertight=False))==1,name
        export_step(original,out/'CAD'/(printable+'.step'))

if __name__=='__main__':
    key=(sys.argv[1] if len(sys.argv)>1 else 'B').upper()
    assert key in fit_offsets
    save('carrier'+key,make_carrier(key),'03 Pi carrier - full posts '+key)
