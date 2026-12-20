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
body,carrier,frame,speaker,panel=[get(n) for n in ('body','carrier','frame','speaker','panel')]
frame=Pos(0,0,rear)*get('threadC')
ring,badge=get('ring'),get('badge')
lock=solid(tall/'lock.brep')
keyboard=solid(integrated/'keyboard.brep'); floor=solid(integrated/'floor.brep')
speakers=[side(n)*speaker for n in (-1,1)]
frames=[side(n)*frame for n in (-1,1)]
screws=[side(n)*m4(x,y) for n in (-1,1) for x,y in holes(0)]
def carrier_screw(x,y):
    head=cy(x,y,-33.7,-30.7,2.75)
    socket=extrude(Pos(x,y,-33.8)*RegularPolygon(2.5/sqrt(3.),6),amount=1.55)
    return (head-socket)+cy(x,y,-30.7,-24.7,1.5)
head_screws=[carrier_screw(x,y) for x,y in fasteners]
def rear_m3(x,y):
    # Nominal DIN 912 / ISO 4762 screw reference with a hex recess.
    head=cy(x,y,-85.25,-82.25,2.75)
    socket=extrude(Pos(x,y,-85.4)*RegularPolygon(2.5/sqrt(3.),6),amount=1.55)
    return (head-socket)+cy(x,y,-82.25,-76.25,1.5)
cover_screws=[rear_m3(x,y) for x,y in rearfix]
glass=shift*rr(-4.5,-.4,-2.4,-1.2,86,57,1.)
pcb=shift*rr(-4,0,-25.2,-23.6,85,56,2.8)
for x,y in pi_holes:pcb-=cy(x,y,-22,-19,1.4)
# A deliberately tall envelope for the upward USB-A elbow. Only a short
# length of that envelope would normally be occupied by the plug itself.
keyboard_elbow=delta*box(-62.5,-54.5,-20.35,4.,-21.05,-10.55)
keyboard_rise=delta*box(-62.5,-54.5,-20.35,44.,-22.,-8.)
keyboard_wire=delta*Pos(-58.5,4.,-15.8)*Rot(X=-90)*cy(0,0,0,36,2.15)
# 6.5 mm high clearance sweep starting directly below each speaker.
def runway(n):
    return box(*sorted((X+n*19.,X+n*34.0)),-50.50,-44.0,-120,-45.)

count=0
def clear(note,a,b):
    global count
    ab=a.bounding_box();bb=b.bounding_box()
    if all(min(t1,t2)>max(b1,b2)+1e-6 for b1,b2,t1,t2 in zip(ab.min,bb.min,ab.max,bb.max)):
        common=a.intersect(b)
        v=0 if common is None else sum(s.volume for s in common.solids())
        assert v<.008,(note,round(v,4))
    count+=1
def verify():
    # Use the actual flat front wire bounds as the datum, excluding the foot.
    face=max((f for f in body.faces() if abs(f.center().Z-7.6)<1e-5),key=lambda f:f.area)
    for n,s in [('front face',face),('glass',glass),('outline',ring)]:
        c=s.bounding_box().center()
        x0,y0=(X+MX,Y+MY) if n=='glass' else (X,Y)
        assert abs(c.X-x0)<.005 and abs(c.Y-y0)<.005,(n,c)
        print(n, 'centre',round(c.X,3),round(c.Y,3))
    for z,expected in [(-3.,136.8),(-80.,115.2)]:
        plane=body.intersect(Plane.XY.offset(z))
        width=max(f.bounding_box().max.X for f in plane)-min(f.bounding_box().min.X for f in plane)
        print('Housing width at',z,'=',round(width,2))
        assert abs(width-expected)<.02
    print('Lit centre aligned to housing using photo estimate. PCB and glass are offset intentionally.')
    for o in [body,carrier,pcb,glass,*head_screws,elbow,plug,wire,*speakers,*frames]:
        clear('USB upward corridor',o,keyboard_rise)
    print('Vertical USB-A channel checked, 8 x 14 over 64.35 height')
    for name,a,b in [('foot and keys',mount*body,keyboard),('latch',body,shoe*Pos(0,-26,0)*lock),
                     ('ring',body,ring),('badge',body,badge),('carrier',body,carrier),
                     ('rear panel',body,panel),('frame and speaker',frame,speaker)]:
        clear(name,a,b)
    for i,t in enumerate((2,10,30)):
        clear(('keyboard lift',t),keyboard,dock*Pos(0,t,0)*tilt_pose*body)
    for t in (16,34,68):clear(('sliding latch',t),body,shoe*Pos(t,-26,0)*lock)
    for x,y in holes(0):
        clear(('screw to ear',x,y),speaker,m4(x,y))
        clear('M4 approach',speaker,cy(x,y,seat+ear,seat+ear+50,3.52))
        clear('M4 approach vs frame',frame,cy(x,y,seat+ear,seat+ear+50,3.52))
        clear('pilot is open',frame,cy(x,y,seat-12.1,seat+.1,1.69))
    for y in (-20.9,20.9):
        clear('cone outward travel 1.6',frame,cy(0,y,front-3.15,front+.02,17.78))
    print('Original keyboard, sliding latch, trim, frame, screw head, pilot and speaker envelope checked.')
    for i,n in enumerate((-1,1)):
        for j,s in enumerate([frames[i],speakers[i],*screws[4*i:4*i+4]]):
            for obj in [body,carrier,panel,*head_screws]:clear(('installed',n,j),obj,s)
        # Conservative constant profiles cover the entire rear-to-front travel.
        sweep1=box(-24,24,-52.8,52.8,rear,plate)
        sweep2=box(-22.5,22.5,-50,50,front-1.55,front+21.1)
        for s in (sweep1,sweep2):
            bb=(side(n)*s).bounding_box()
            clear(('slide',n),body,box(bb.min.X,bb.max.X,bb.min.Y,bb.max.Y,-115,bb.max.Z))
        for x,y in holes(0):
            for k in (0,8,25,47):
                clear(('post',x,y,k),body,side(n,k)*post(x,y))
        for y in (-20.9,20.9):
            clear('outward travel to wall',body,side(n)*cy(0,y,front-3.15,front+.02,17.78))
        clear(('lead in motion',n),body,runway(n))
        for ob in (frames[i],speakers[i],*head_screws,carrier):
            clear(('lead from box',n),ob,runway(n))
        lead=box(-13,-9,-53.25,-50,front+12,front+24)+box(-13,-9,-53.25,-35,front+21.5,front+24)+box(-13,-9,-38,-35,front+21.5,front+34)
        for item in (body,frames[i],speakers[i],panel):clear('wire route from box',item,side(n)*lead)
    print('Both side rails, M4s, covers, wire exits, driver gaps and insertion checked.')
    for group,a,b in [(fasteners,-30.7,-28.3),(rearfix,-82.25,-80.75)]:
        for x,y in group:
            for obj in [body,carrier,panel] if group is rearfix else [body,carrier]:
                clear('driver',obj,cy(x,y,-119,a-.05,2.84))
                clear('clearance bore',obj,cy(x,y,a-.01,b,1.499))
            clear('pilot',body,cy(x,y,b-.05,b+(11.399 if group is rearfix else 10.699),1.499))
    for a,b in combinations([carrier,glass,pcb,keyboard_elbow,body],2):clear('upper',a,b)
    for o in (body,carrier):
        clear('deck harness',o,box(-63,-47,-94,-10,-25.4,-12.6))
        clear('turn behind carrier',o,box(-60,-48,-43.8,-35.6,-32.5,-17))
        clear('speaker pair turn',o,box(-54,-22,-46.8,-37.5,-32.5,-26.3))
        clear('board stack',o,shift*box(-46.5,38.5,-28,28,-25.2,-2.4))
    for x,y in pi_holes:
        clear('Post axial opening',carrier,cy(x,y,pilot_z+.05,board_z+.1,1.04))
        clear('Pi board clearance',pcb,cy(x,y,-24.15,-17.5,1.275))
    for a,b in combinations([ *speakers, *frames,panel],2):clear('stereo bay',a,b)
    clear('badge and bezel',ring,badge)
    clear('LCD sightline',ring,box(X-37,X+37,Y-25,Y+25,2.98,16))
    clear('LCD sightline',body,box(X-37,X+37,Y-25,Y+25,2.98,16))
    # Rigid outer bounds of the bare board sockets, with unplugged leads.
    ports=[shift*box(-49.5,-31.,-26.1,25.6,-23.6,-8.6),
           shift*box(-4.4,31.9,22.,29.2,-23.6,-20.1)]
    for ob in [carrier,pcb,glass,keyboard_rise,*ports]:
        for t in (2,8,25,42,58,78,100):
            clear(('carrier load',t),body,Pos(-MX if t>=25 else 0,0,-t)*ob)
    for item in [carrier,*frames,*speakers,body,*screws,panel,*cover_screws]:
        clear('central routing space',item,box(X-23,X+23,Y-34,Y+34,-79,-54.2))
    for s in [*head_screws,*cover_screws]:clear('hardware to speakers',s,Compound(children=speakers))
    print('Pi ports, screw access, preplugged keyboard elbow, wire routes and carrier load checked.',count,'total clearance checks')
# Cable is illustrative. The flat elbow envelope is 27 x 12 x 7 mm.
def xbox(x0,x1,y,z,w,h,r):
    return Pos(x0,0,0)*extrude(Plane.YZ*Pos(y,z)*RectangleRounded(w,h,r),amount=x1-x0,dir=(1,0,0))
def elbow_shape():
    a = xbox(1.6,28.6,42.3,-17.4,12.,7.,2.95)
    a += box(18.25,26.35,29.8,36.45,-18.65,-16.15)
    return a
elbow=delta*elbow_shape()
plug=delta*(xbox(-15.4,1.6,42.3,-17.4,13.2,8.0,2.25)+xbox(-23.4,-14.4,42.3,-17.4,8.,7.,2.8))
wire=cable(2.2)
def power_check():
    guard=cable(2.4)
    assert guard.is_valid and wire.is_valid
    for title,part in [('elbow',elbow),('plug',plug),('lead with 0.2 radial allowance',guard)]:
        for i,ob in enumerate([body,carrier,panel,*frames,*speakers,*screws,*head_screws,*cover_screws,keyboard_elbow,glass,pcb]):
            clear((title,i),ob,part)
        print('Power fit OK',title)
    for t in (1,5,15,35,55,80):
        clear('lift back',Pos(0,0,-t)*panel,guard)
        for obj in [*frames,*speakers,*screws]:clear('speaker slides in',Pos(0,0,-t)*obj,guard)
        for obj in [elbow,plug]:clear(('plug during insertion',t),Pos(-MX if t>=25 else 0,0,-t)*obj,body)
    # Entry with rear cover loose, then slide the cover into the rebate.
    for dy in (0.,1.,1.5,2.,2.5,3.,4.,6.,9.):
        clear('cord entering rounded seat',Pos(0,dy,-10.)*panel,cy(-38.5,-47.45,-113.,-86.,2.6))
    print('Rear cover and speaker slide past power lead. 5.2 mm cord gauge passes the open throat.')
powered=[('Flat elbow reference',elbow,'dimgray','Elbow'),('Power plug reference',plug,'ivory','PowerPlug'),('Cable reference',wire,'coral','PowerLine'),('Keyboard plug clearance',keyboard_elbow,'dimgray','KeyboardElbow')]
def assemble():
    components=[]
    m=mount.position
    (tmp/'render/pose.json').write_text(json.dumps({'angle':90-tilt,'y':m.Y,'z':m.Z}))
    for sign,tag in [(-1,'L'),(1,'R')]:
        guide=box(*sorted((X+sign*16,X+sign*32)),-50.,-49.5,-80.,-39.)
        export_stl(mount*guide,tmp/'render'/('Runway'+tag+'.stl'))

    def add(name,s,col,pose=mount,mesh=None):
        a=pose*s
        a.label=name;a.color=Color(col)
        components.append(a)
        if mesh:export_stl(a,tmp/'render'/(mesh+'.stl'),tolerance=.03,angular_tolerance=.11)
    for n,o in [('Keyboard',keyboard),('Inset floor',floor)]:add(n,o,'cornsilk',Pos(),n.split()[0])
    add('Sliding latch',lock,'coral',dock*Pos(0,-26,0))
    for n,o in [('Shell',body),('Panel',panel),('Carrier with four integral posts B',carrier),('Left frame C',frames[0]),('Right frame C',frames[1])]:
        add(n,o,'cornsilk',mesh=n.split()[0])
    add('Chin badge',badge,'coral',mesh='Badge')
    add('Outline',ring,'pink',mesh='Ring')
    for i,s in enumerate(speakers):
        add(('Left','Right')[i]+' speaker reference',s,'gray20',mesh='box'+str(i))
    for name,group in [('M4 x 12',screws),('Carrier M3 x 6',head_screws),('Rear M3 x 6',cover_screws)]:
        for j,o in enumerate(group):add(name+' '+str(j+1),o,'silver')
        export_stl(mount*Compound(children=group),tmp/'render'/(('CarrierM3' if group is head_screws else name.split()[0])+'.stl'),tolerance=.025,angular_tolerance=.11)
    add('Pi 5 board reference',pcb,'darkgreen',mesh='board')
    add('Display reference',glass,'dimgray')
    add('Active LCD estimate',rr(X,Y,2.8,2.9,72.,48.,.15),'lightblue')
    for title,part,color,key in powered:add(title,part,color,mesh=key)
    add("Pico cord reference",keyboard_wire,"gray20",mesh="PicoCord")
    overall=Compound(children=components,label='Mona stereo CRT')
    export_stl(mount*glass,tmp/'render/GlassRef.stl',tolerance=.025,angular_tolerance=.11)
    print('Envelope',overall.bounding_box())
    export_step(overall,out/'CAD'/'Mona - centred display.step')
if __name__=='__main__':
    if 'power' in sys.argv:power_check()
    if 'verify' in sys.argv:verify()
    if 'export' in sys.argv:assemble()
