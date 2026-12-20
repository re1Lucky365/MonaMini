"""Verify the exported LCD carrier, rear closure and optional glue-in inserts.
Run with cadquery-ocp 8 and the directory containing the three exported STEP files.
"""
from screen_and_cover import *
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.TopAbs import TopAbs_FACE
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.TopoDS import TopoDS

src = Path(sys.argv[1]).resolve()
shell = step(ROOT/'CAD/02 Classic Four shell - face up.step')
frame = step(ROOT/'CAD/03 Centred pink frame.step')
plate = step(src/(CARRIER+'.step'))
old = step(TILT/'CAD/01 Pi carrier - USB up B.step')
carrier = move(plate,*OFFSET)
inset='--inset' in sys.argv
flush='--flush' in sys.argv or inset
if flush:
    from flush_base import SHELL,LID,STRIP,RISE,FLOOR,BOTTOM,TOP,rail
if inset:
    from inset_back import INSET,SLOT_X,MOUTH,REAR,RAMP_END
    shell=step(src/(INSET+'.step'))
    back=step(ROOT/'Flat back/01 Daisy back - face down - no notch.step')
    inserts=None
elif flush:
    shell=step(src/(SHELL+'.step'))
    back=step(src/(LID+'.step'))
    inserts=step(src/(STRIP+'.step'))
else:
    back=step(src/(COVER+'.step'))
    inserts=step(src/(INSERTS+'.step'))
for obj,n in [(plate,1),(back,1),(inserts,1 if flush else 2),(shell,1)]:
    if obj is not None: check(obj,n)

def centres(obj,r,z1,z2):
    points=set()
    ex=TopExp_Explorer(obj,TopAbs_FACE)
    while ex.More():
        face=TopoDS.Face(ex.Current())
        surf=BRepAdaptor_Surface(face)
        if surf.GetType()==GeomAbs_Cylinder:
            c=surf.Cylinder()
            if abs(c.Radius()-r)<1e-5 and abs(c.Axis().Direction().Z())>.99999:
                b=bounds(face)
                if abs(b[2]-z1)<.001 and abs(b[5]-z2)<.001:
                    points.add(tuple(round(k,3) for k in (c.Location().X(), c.Location().Y())))
        ex.Next()
    return points

def clear(a,b,name):
    v=volume(join(a,b,BRepAlgoAPI_Common))
    assert abs(v)<.001,(name, v,bounds(join(a,b,BRepAlgoAPI_Common)))

assert centres(old,3.2,-28.3,-21.2)==set(POSTS)
assert centres(plate,3.2,-28.3,-21.2)=={(x+1.,y) for x,y in POSTS}
assert centres(plate,1.5,-30.7,-28.3)==centres(old,1.5,-30.7,-28.3)
assert len(centres(carrier,1.5,-30.7,-28.3))==4
assert centres(carrier,1.5,-30.7,-28.3)==centres(shell,1.5,-28.3,-17.6)
assert len(centres(back,1.5,-81.55,-80.05))==4
assert centres(back,1.5,-81.55,-80.05)==centres(shell,1.5,-80.05,-68.)
print('Pi seats +1.00 X. All eight outer mounting centres match the installed shell.')
# 86 x 57 display. Keep its original Z and Y. Test a slightly larger
# rectangular envelope than the radiused glass and connector references.
dx=OFFSET[0]+SHIFT
dy=OFFSET[1]
def board(*dims):return move(box(*dims),dx-5,dy+6.4,4)
glass=board(-47.5,-28.9,-2.4,38.5,28.1,-1.2)
pcb=board(-46.5,-28.,-25.2,38.5,28.,-23.6)
usb=move(box(-62.5,-20.35,-21.05,-54.5,4.,-10.55),dx,dy,0)
# Keep the original upper route test for the Pico connector.
riser=move(box(-62.5,-20.35,-22.,-54.5,44.,-8.),dx,dy,0)
ports=[
    board(-49.5,-26.1,-23.6,-31.,25.6,-8.6),
    board(-4.4,22.,-23.6,31.9,29.2,-20.1)]
power=move(box(1.6,36.3,-23.375,28.6,48.3,-11.425),dx,dy,0)
plug=move(box(-15.4,35.7,-21.4,1.6,48.9,-13.4),dx,dy,0)
for name,obj in [('USB-C elbow',power),('power plug',plug),('glass',glass),('board',pcb),('plate',carrier),('USB elbow',usb),('riser',riser),('ports',compound(ports))]:
    clear(obj,shell,name)
    print(name,'clear',bounds(obj),flush=True)
clear(glass,frame,'glass and frame')
print('Nominal right edge gap to pocket',round(X-3.92+44.5-bounds(glass)[3],2),'mm')
clear(back,shell,'plate in shell')
if inserts is not None:
    clear(inserts,shell,'inserts in shell')
    clear(inserts,blank_panel(),'inserts on previous cover')
if inset:
    assert abs(bounds(back)[2]-bounds(shell)[2]-1.05)<.001
    # A plugged-in lead can enter with the panel off. Move a 5.6 mm
    # gauge continuously from the back all the way to the underside bend.
    clear(box(SLOT_X-2.80,Y-65,-89,SLOT_X+2.80,Y-50,-68),shell,'rear lead passage')
    print('Stock panel recessed 1.05 mm. Lead entrance passed the 5.6 mm gauge.')
    for a,b in [(X-46,SLOT_X-3.55),(SLOT_X+3.55,X+46)]:
        land=box(a,Y-57.15,REAR+.01,b,Y-55.,-80.28)
        assert abs(volume(join(land,shell,BRepAlgoAPI_Cut)))<.001
clear(back,carrier,'cover to carrier')
if flush:
    from OCP.BRepTools import BRepTools
    from OCP.TopoDS import TopoDS_Shape
    s=TopoDS_Shape()
    assert BRepTools.Read_s(s,str(Path(__file__).parent/'assets/speaker.brep'),BRep_Builder())
    speakers=[]
    for n in (-1,1):
        t=gp_Trsf()
        t.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(0,1,0)),-n*math.pi/2)
        driver=move(BRepBuilderAPI_Transform(move(s,0,0,83.4),t,True).Shape(),
                    X+n*46.70,Y-1.75+RISE,-57.05)
        speakers.append(driver)
        print('Actual driver',n,bounds(driver),flush=True)
        for ob in (shell,carrier,back):
            clear(driver,ob,'speaker in housing')
        slide=rail(n,25.60,46.70,BOTTOM,TOP,-125.,-34.55)
        clear(shell,slide,'speaker slide')
        clear(shell,rail(n,46.70,48.50,-41+RISE,37.8+RISE,-125.,-35.),'cone slide')
        clear(back,rail(n,25.60,46.70,BOTTOM,TOP,-79.55,-34.55),'rear tabs')
        if inset:
            clear(shell,rail(n,18.5,43.95,MOUTH+.01,BOTTOM,-109.,RAMP_END),'lead ramp')
        lane=rail(n,18.5,43.95,FLOOR+.01,BOTTOM,RAMP_END if inset else -109.,-34.55)
        for ob in (shell,carrier,riser):
            clear(ob,lane,'open wire slide')
        clear(back,rail(n,18.5,43.95,FLOOR+.01,BOTTOM,-80.,-34.55),'lead and cover')
        for k in range(-8,9):
            y=Y+4.65*k
            clear(shell,box(min(X+n*51,X+n*70),y-1.40,-57.55,
                             max(X+n*51,X+n*70),y+1.40,-56.55),'open side grille')
        print('Body, cone, slide, grille and lower lead path clear',n,flush=True)
    for gap in (1.,4.,12.,25.):
        clear(move(back,0,0,-gap),shell,'backplate travel')
    if '--reference' in sys.argv:
        # Siblings of Print for the Blender clearance check. Never slice these.
        for n,ob in zip((-1,1),speakers):
            assert BRepMesh_IncrementalMesh(ob,.018,False,.08,True).IsDone()
            w=StlAPI_Writer()
            w.ASCIIMode=False
            assert w.Write(ob,str(src.parent/f'Driver{n}.stl'))
        writer=STEPControl_Writer()
        writer.Transfer(compound([shell,back,carrier,frame,*speakers,glass]),STEPControl_AsIs)
        assert writer.Write(str(src.parent/'Fit assembly.step'))==IFSelect_RetDone
    print('Nominal wire clearance',round(BOTTOM-FLOOR,3),'mm')
else:
    for sign in (-1,1):
        xmin,xmax=sorted((X+sign*25.60,X+sign*46.70))
        clear(back,box(xmin,Y-51.75,-79.55,xmax,Y+48.25,-34.55),'speaker')
        xmin,xmax=sorted((X+sign*18.5,X+sign*43.95))
        clear(back,box(xmin,Y-58.55,-80.,xmax,Y-51.75,-34.55),'lead channel')
        for gap in (0,1.5,6,11):
            clear(move(lip(sign,False),0,0,-gap),shell,'rear lip travel')
    print('Full panel and separate inserts clear the shell. Both speakers and internal wire paths clear.')
