"""Bezel-only revision for the already printed centred case. Run 'python close_fit.py trim'."""
from pathlib import Path
import build as cad
from build123d import (Pos,Rot,RectangleRounded,Polygon,loft,extrude,export_stl,import_brep)
from build import X,Y,rr,skin,mount,tmp
old=cad.out
dest=old/'Edge to edge'
cad.out=dest
for directory in ('Print','CAD','Preview'):
    (dest/directory).mkdir(parents=True,exist_ok=True)

# Coordinates from scan_fit.py. +X right and +Y up seen from in front.
dx,dy=1.65,-.70
w,h,r=71.30,47.50,1.75
def throat(z):
    return Pos(X+dx,Y+dy,z)*RectangleRounded(w,h,r)

def tapered_aperture():
    # The flare transitions towards the midpoint of the existing case.
    return loft([throat(3.8),throat(4.70),*[
        Pos(X+dx*f,Y+dy*f,z)*RectangleRounded(a,b,c) for z,a,b,c,f in (
            (5.20,72.50,48.65,2.3,.99),
            (5.85,75.30,51.00,3.6,.89),
            (7.90,89.90,62.50,9.1,.26),
            (8.42,93.60,65.20,10.1,.10),
            (9.00,96.90,67.90,10.6,.025),
            (9.23,98.90,69.90,10.95,0),
            (9.45,101.40,72.40,11.30,0))]],ruled=True)
def finish():
    rim=skin([(4,107.2,78.2,13.3),(4.45,108.1,79.1,13.75),(8.20,108.1,79.1,13.75),
              (8.74,107.02,78.02,13.21),(9.03,106.24,77.24,12.82),(9.25,105.2,76.2,12.3),
              (9.32,104,75,11.7)])
    # Engrave a triangle on the flat back, pointing to the top edge.
    up=extrude(Pos(X,Y+35.2,3.85)*Polygon((-2.3,-1.5),(2.3,-1.5),(0,2.1),align=None),amount=.8)
    return (rim-tapered_aperture()-up).clean()

def trial():
    # Front flange stops on the old 00 fixture at Z 4.7. The register
    # runs 0.55 mm back into its 0.70 mm window without touching the LCD.
    flange=rr(X,Y,4.70,5.31,83.60,59.40,6.45)
    register=rr(X,Y,4.15,4.76,77.10,52.90,3.75)
    notch=cad.cy(X,Y+29.9,4.60,5.40,1.70)
    # The trial is printed with the visible face on the plate and the
    # register up. Keep this short inner wall upright for a clean lip.
    return ((flange+register)-rr(X+dx,Y+dy,4.0,5.5,w,h,r)-notch).clean()

def reference(name):
    return import_brep(Path('qa/data')/(name+'.brep'))
def clear(solid, tool):
    result=solid.intersect(tool)
    assert result is None or sum(part.volume for part in result.solids())<1.e-5
if __name__=='__main__':
    bezel=finish()
    test=trial()
    cad.save('ring',bezel,'01 Pink bezel - edge to edge',Rot(X=90))
    cad.save('mask',test,'00 Slip-in check for existing fixture',Rot(X=180))
    # Mechanical fit against the unmodified printed parts, plus an open sightline.
    for new,existing in [(bezel,reference('body')),(test,reference('test'))]:
        clear(new,existing)
        assert new.bounding_box().min.Z>=3.999
        clear(new,rr(X+dx,Y+dy,3.75,10,w-.01,h-.01,r))
        # Confirm the throat, including its centre, on the actual B-rep.
        from build123d import Plane,section
        loop=sorted(section(new,Plane.XY.offset(4.48)).wires(),key=lambda l:l.length)[-2]
        bounds=loop.bounding_box()
        for a,b in zip([bounds.size.X,bounds.size.Y,bounds.center().X,bounds.center().Y],[w,h,X+dx,Y+dy]):
            assert abs(a-b)<.001,(a,b)
        print('Clear of mating part. Window',bounds.size,'centre',bounds.center(),flush=True)
    assert (bezel.bounding_box().size-reference('ring').bounding_box().size).length<1.e-4
    export_stl(mount*bezel,tmp/'render/Ring.stl',tolerance=.018,angular_tolerance=.08)
