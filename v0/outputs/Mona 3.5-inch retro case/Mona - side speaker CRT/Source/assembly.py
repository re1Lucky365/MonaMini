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
ring,badge,lock=[solid(tall/(n+'.brep')) for n in ('ring','badge','lock')]
badge=Pos(0,0,5.6)*badge
keyboard=solid(integrated/'keyboard.brep'); floor=solid(integrated/'floor.brep')
speakers=[side(n)*speaker for n in (-1,1)]
frames=[side(n)*frame for n in (-1,1)]
amps=[rr(-51,s*13.7,-49.5,-48,18.8,18.8,1.2) for s in (-1,1)]
screws=[side(n)*m4(x,y) for n in (-1,1) for x,y in holes(0)]
spacers=[cy(x,y,-28.2,-25.2,3.2)-cy(x,y,-29,-25,1.4) for x,y in pi_holes]
head_screws=[cy(x,y,-57.1,-54.6,2.38)+cy(x,y,-54.6,-42.6,1.25) for x,y in fasteners]
cover_screws=[cy(x,y,-112.1,-109.6,2.38)+cy(x,y,-109.6,-97.6,1.25) for x,y in rearfix]
glass=rr(-4.5,-.4,-2.4,-1.2,86,57,1.)
pcb=rr(-4,0,-25.2,-23.6,85,56,2.8)
for x,y in pi_holes:pcb-=cy(x,y,-26,-23,1.4)
mic=box(-67.5,-49.5,-12,10,-24.4,-6.4)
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
    for name,a,b in [('foot and keys',mount*body,keyboard),('latch',body,Pos(0,-26,0)*lock),
                     ('ring',body,ring),('badge',body,badge),('carrier',body,carrier),
                     ('rear panel',body,panel),('frame and speaker',frame,speaker)]:
        clear(name,a,b)
    for i,t in enumerate((2,10,30)):
        clear(('keyboard lift',t),keyboard,mount*Pos(0,t,0)*body)
    for t in (16,34,68):clear(('sliding latch',t),body,Pos(t,-26,0)*lock)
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
        lead=box(-13,-9,-53.25,-50,front+12,front+24)+box(-13,-9,-53.25,-35,front+21.5,front+24)+box(-13,-9,-38,-35,front+21.5,front+34)
        for item in (body,frames[i],speakers[i],panel):clear('wire route from box',item,side(n)*lead)
    print('Both side rails, M4s, covers, wire exits, driver gaps and insertion checked.')
    for group,a,b in [(fasteners,-54.6,-52),(rearfix,-109.6,-106.6)]:
        for x,y in group:
            for obj in [body,carrier,panel] if group is rearfix else [body,carrier]:
                clear('driver',obj,cy(x,y,-119,a-.05,3.05))
                clear('clearance bore',obj,cy(x,y,a-.01,b,1.25))
            clear('pilot',body,cy(x,y,b-.05,b+9.8,1.03))
    for a,b in combinations([carrier,*spacers,glass,pcb,mic,body],2):clear('upper',a,b)
    for name,v in landscape.port_probes(SimpleNamespace(box=box)):
        for o in [body,carrier,*frames,*speakers]:clear(name,o,v)
    for o in (body,carrier):
        clear('deck harness',o,box(-63,-47,-94,-10,-25.4,-12.6))
        clear('board stack',o,box(-46.5,38.5,-28,28,-25.2,-2.4))
    for n in (-1,1):
        amp=box(-61,-41,n*13.7-10,n*13.7+10,-49.6,-28.4)
        pair=box(-37,-30,n*20-3.4,n*20+3.4,-59,-38.)
        for item in (carrier,*speakers,pcb,body,mic):
            clear('amplifier envelope',amp,item)
            clear('feedthrough',pair,item)
    for ob in [carrier,mic,pcb,glass]:
        for t in (2,8,25,42,58,78,100):
            clear(('carrier load',t),body,Pos(0,0,-t)*ob)
    for item in [carrier,*frames,*speakers,body,*screws,panel]:
        clear('central routing space',item,box(X-33,X+33,-36,36,-101,-57.2))
    print('Pi ports, screw access, amp and mic space, wire routes and carrier load checked.',count,'total clearance checks')
def assemble():
    components=[]
    def add(name,s,col,pose=mount,mesh=None):
        a=pose*s
        a.label=name;a.color=Color(col)
        components.append(a)
        if mesh:export_stl(a,tmp/'render'/(mesh+'.stl'),tolerance=.03,angular_tolerance=.11)
    for n,o in [('Keyboard',keyboard),('Inset floor',floor)]:add(n,o,'cornsilk',Pos(),n.split()[0])
    add('Sliding latch',lock,'coral',mount*Pos(0,-26,0))
    for n,o in [('Shell',body),('Panel',panel),('Dual amp carrier',carrier),('Left frame',frames[0]),('Right frame',frames[1])]:
        add(n,o,'cornsilk',mesh=n.split()[0])
    add('Chin badge',badge,'coral',mesh='Badge')
    add('Outline',ring,'pink',mesh='Ring')
    for i,s in enumerate(speakers):
        add(('Left','Right')[i]+' speaker reference',s,'gray20',mesh='box'+str(i))
        add('MAX98357A '+str(i+1)+' reference',amps[i],'purple',mesh='amp'+str(i))
    for name,group in [('M4 x 12',screws),('M2.5 x 12',head_screws),('Rear M2.5 x 12',cover_screws),('Pi spacer',spacers)]:
        for j,o in enumerate(group):add(name+' '+str(j+1),o,'silver')
        export_stl(mount*Compound(children=group),tmp/'render'/(name.split()[0]+'.stl'),tolerance=.025,angular_tolerance=.11)
    add('Pi 5 board reference',pcb,'darkgreen',mesh='board')
    add('Display reference',glass,'dimgray')
    add('Mic reference',mic,'dimgray',mesh='Mic')
    overall=Compound(children=components,label='Mona stereo CRT')
    print('Envelope',overall.bounding_box())
    export_step(overall,out/'CAD'/'Mona side speakers - enclosure assembly.step')
if __name__=='__main__':
    if 'verify' in sys.argv:verify()
    if 'export' in sys.argv:assemble()
