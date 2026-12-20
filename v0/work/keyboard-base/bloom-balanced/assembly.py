from build import *
from itertools import combinations
from types import SimpleNamespace
sys.path.insert(0,str(base))
_old_cache=sys.pycache_prefix
sys.pycache_prefix=str(tmp/"bytecode")
import landscape
sys.pycache_prefix=_old_cache

def solid(path):
    p=import_brep(path)
    assert p.is_valid and len(p.solids())==1,path
    return p
def get(n):return solid(tmp/'data'/(n+'.brep'))
body,carrier,speaker,panel=[get(n) for n in ('body','carrier','speaker','panel')]

carrier=Pos(0,face.RAISE,0)*carrier
ring,badge=get('ring'),Pos(BX-X,BY-(Y-47.5),0)*get('badge')
lock=solid(tall/'lock.brep')
keyboard=solid(integrated/'keyboard.brep'); floor=solid(integrated/'floor.brep')
speakers=[side(n)*speaker for n in (-1,1)]


def carrier_screw(x,y):
    head=cy(x,y,-33.7,-30.7,2.75)
    socket=extrude(Pos(x,y,-33.8)*RegularPolygon(2.5/sqrt(3.),6),amount=1.55)
    return (head-socket)+cy(x,y,-30.7,-24.7,1.5)
head_screws=[carrier_screw(x,y) for x,y in fasteners]
def rear_m3(x,y):
    # Nominal DIN 912 / ISO 4762 screw reference with a hex recess.
    head=cy(x,y,-84.55,-81.55,2.75)
    socket=extrude(Pos(x,y,-84.7)*RegularPolygon(2.5/sqrt(3.),6),amount=1.55)
    return (head-socket)+cy(x,y,-81.55,-75.55,1.5)
cover_screws=[rear_m3(x,y) for x,y in rearfix]
glass=shift*rr(-4.5,-.4,-2.4,-1.2,86,57,1.)
pcb=shift*rr(-4,0,-25.2,-23.6,85,56,2.8)
for x,y in pi_holes:pcb-=cy(x,y,-22,-19,1.4)
# A deliberately tall envelope for the upward USB-A elbow. Only a short
# length of that envelope would normally be occupied by the plug itself.
keyboard_elbow=delta*box(-62.5,-54.5,-20.35,4.,-21.05,-10.55)
keyboard_rise=delta*box(-62.5,-54.5,-20.35,44.,-22.,-8.)
keyboard_wire=delta*Pos(-58.5,4.,-15.8)*Rot(X=-90)*cy(0,0,0,36,2.15)
count=0
failures=[]
def clear(note,a,b):
    global count
    ab=a.bounding_box();bb=b.bounding_box()
    if all(min(t1,t2)>max(b1,b2)+1e-6 for b1,b2,t1,t2 in zip(ab.min,bb.min,ab.max,bb.max)):
        common=a.intersect(b)
        v=0 if common is None else sum(s.volume for s in common.solids())
        if v>.002:
            failures.append(note)
            print('FAIL',note,round(v,3),[(tuple(round(p,2) for p in u.bounding_box().min-Vector(X,Y,0)),tuple(round(p,2) for p in u.bounding_box().max-Vector(X,Y,0))) for u in common.solids()[:2]],flush=True)
    count+=1
def xbox(x0,x1,y,z,w,h,r):
    return Pos(x0,0,0)*extrude(Plane.YZ*Pos(y,z)*RectangleRounded(w,h,r),amount=x1-x0,dir=(1,0,0))
def elbow_shape():
    a = xbox(1.6,28.6,42.3,-17.4,12.,7.,2.95)
    a += box(18.25,26.35,29.8,36.45,-18.65,-16.15)
    return a
elbow=delta*elbow_shape()
plug=delta*(xbox(-15.4,1.6,42.3,-17.4,13.2,8.0,2.25)+xbox(-23.4,-14.4,42.3,-17.4,8.,7.,2.8))
wire=cable(2.2)
powered=[('Flat elbow reference',elbow,'dimgray','Elbow'),('Power plug reference',plug,'ivory','PowerPlug'),('Cable reference',wire,'coral','PowerLine'),('Keyboard plug clearance',keyboard_elbow,'dimgray','KeyboardElbow')]
def assemble():
    components=[]
    m=mount.position
    (tmp/'render/pose.json').write_text(json.dumps({'angle':90-tilt,'y':m.Y,'z':m.Z}))
    for sign,tag in [(-1,'L'),(1,'R')]:
        guide=box(*sorted((X+sign*18.5,X+sign*43.95)),-52.45,-46.,-86.,-34.55)
        export_stl(mount*guide,tmp/'render'/('Runway'+tag+'.stl'))

    def add(name,s,col,pose=mount,mesh=None):
        a=pose*s
        a.label=name;a.color=Color(col)
        components.append(a)
        if mesh:export_stl(a,tmp/'render'/(mesh+'.stl'),tolerance=.03,angular_tolerance=.11)
    for n,o in [('Keyboard',keyboard),('Inset floor',floor)]:add(n,o,'cornsilk',Pos(),n.split()[0])
    add('Sliding latch',lock,'coral',dock*Pos(0,-26,0))
    for n,o in [('Shell',body),('Panel',panel),('Carrier with four integral posts B',carrier)]:
        add(n,o,'cornsilk',mesh=n.split()[0])
    add('Chin badge',badge,'coral',mesh='Badge')
    add('Outline',ring,'pink',mesh='Ring')
    for i,s in enumerate(speakers):
        add(('Left','Right')[i]+' speaker reference',s,'gray20',mesh='box'+str(i))
    for name,group in [('Carrier M3 x 6',head_screws),('Rear M3 x 6',cover_screws)]:
        for j,o in enumerate(group):add(name+' '+str(j+1),o,'silver')
        export_stl(mount*Compound(children=group),tmp/'render'/(('CarrierM3' if group is head_screws else name.split()[0])+'.stl'),tolerance=.025,angular_tolerance=.11)
    add('Pi 5 board reference',pcb,'darkgreen',mesh='board')
    add('Display reference',glass,'dimgray')
    add('Active LCD estimate',rr(X+1.67,Y-.72+face.RAISE,2.8,2.9,72.3,48.5,.15),'lightblue')
    for title,part,color,key in powered:add(title,part,color,mesh=key)
    add("Pico cord reference",keyboard_wire,"gray20",mesh="PicoCord")
    overall=Compound(children=components,label='Mona stereo CRT')
    export_stl(mount*glass,tmp/'render/GlassRef.stl',tolerance=.025,angular_tolerance=.11)
    print('Envelope',overall.bounding_box())
    export_step(overall,out/'CAD'/'Mona - balanced stereo.step')

if __name__=='__main__':assemble()
