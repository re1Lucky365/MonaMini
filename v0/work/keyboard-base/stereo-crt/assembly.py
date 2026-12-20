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
back,carrier,sample,speaker=[get(n) for n in ('back','carrier','sample','speaker')]
pod,trim,ring,badge,lock=[solid(tall/(n+'.brep')) for n in ('pod','trim','ring','badge','lock')]
keyboard=solid(integrated/'keyboard.brep'); floor=solid(integrated/'floor.brep')
speakers=[Pos(x,0,0)*speaker for x in stations]
amps=[rr(-51,s*13.7,-49.5,-48,18.8,18.8,1.2) for s in (-1,1)]
screws=[m4(x,y) for cx in stations for x,y in holes(cx)]
spacers=[cy(x,y,-28.2,-25.2,3.2)-cy(x,y,-29,-25,1.4) for x,y in pi_holes]
head_screws=[cy(x,y,-60.5,-58,2.38)+cy(x,y,-58,-46,1.25) for x,y in fasteners]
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
    clear('test piece and speaker',sample,speaker)
    for i,s in enumerate(speakers):
        for t in [0,.5,3,8,14,22,35]:
            clear(('speaker into housing',i,t),back,Pos(0,0,t)*s)
        clear('carrier to speaker',s,carrier)
        for x,y in holes(stations[i]):
            clear(('screw to ear and head',x,y),s,m4(x,y))
            clear('M4 approach',s,cy(x,y,seat+ear,seat+ear+50,3.52))
            clear('M4 approach vs rim',back,cy(x,y,seat+ear,seat+ear+50,3.52))
            clear('pilot is open',back,cy(x,y,seat-12.1,seat+.1,1.69))
            clear('installed M4 to carrier',carrier,m4(x,y))
    clear('pair',*speakers)
    for x,y in centers:
        clear('diaphragm outward sweep 1.6 mm',back,cy(x,y,front-3.15,front+.02,17.78))
    print('PASS speaker insertion, four-hole gauge, eight M4 approaches and cone clearance.')
    for x,y in fasteners:
        for kind,test in [('driver',cy(x,y,rear-20,-58.05,3.05)),('M2.5',cy(x,y,-58.01,-52,1.25))]:
            for p in [back,carrier,*speakers]:clear((kind,x,y),p,test)
        clear('M2.5 pilot',pod,cy(x,y,-52.05,-45.1,1.03))
    for a,b in combinations([back,carrier,pod,*spacers,glass,pcb,mic],2):clear('upper',a,b)
    for o in (back,carrier):
        for t in (0,2,10,30):
            clear(('keyboard lift',t),keyboard,mount*Pos(0,t,0)*o)
        for t in (0,16,34,68):
            clear('latch withdrawal',o,Pos(t,-26,0)*lock)
        for name,v in landscape.port_probes(SimpleNamespace(box=box)):clear(name,o,v)
        clear('deck harness',o,box(-63,-47,-94,-10,-25.4,-12.6))
        clear('board stack',o,box(-46.5,38.5,-28,28,-25.2,-2.4))
    print('PASS original Pi, front, spacer, port, fastener, sliding latch and lift-off clearances.')
    for sign in (-1,1):
        amp=box(-61,-41,sign*13.7-10,sign*13.7+10,-49.6,-28.4)
        pair=box(-37,-30,sign*20-3.4,sign*20+3.4,-59,-38.)
        for item in (carrier,back,*speakers,pcb,pod,mic):
            clear('amplifier envelope',amp,item)
            clear('feedthrough',pair,item)
    for cx in stations:
        # Both harnesses follow the lower end wall then turn over the speaker backs.
        exit_box=box(cx-13,cx-9,-53.1,-50,-76.8,-57)
        for check in [carrier,back,*speakers]:clear('lead exits',check,exit_box)
    for shape in [carrier,back,*speakers,*screws]:
        clear('wire space behind speaker backs',shape,box(X-45,X+45,-51,24,-60.8,-55.1))
    print('PASS amp envelopes, two lead windows, wire exits and 5.7 mm routing depth.',count,'checks')
def assemble():
    components=[]
    def add(name,s,col,pose=mount,mesh=None):
        a=pose*s
        a.label=name;a.color=Color(col)
        components.append(a)
        if mesh:export_stl(a,tmp/'render'/(mesh+'.stl'),tolerance=.03,angular_tolerance=.11)
    for n,o in [('Keyboard',keyboard),('Inset floor',floor)]:add(n,o,'cornsilk',Pos(),n.split()[0])
    add('Sliding latch',lock,'coral',mount*Pos(0,-26,0))
    for n,o in [('Tall CRT',pod),('Bezel',trim),('Stereo back',back),('Dual amp carrier',carrier)]:
        add(n,o,'cornsilk',mesh=n.split()[0])
    add('Chin badge',badge,'coral')
    add('Outline',ring,'pink')
    for i,s in enumerate(speakers):
        add(('Left','Right')[i]+' speaker reference',s,'gray20',mesh='box'+str(i))
        add('MAX98357A '+str(i+1)+' reference',amps[i],'purple',mesh='amp'+str(i))
    for name,group in [('M4 x 12',screws),('M2.5 x 12',head_screws),('Pi spacer',spacers)]:
        for j,o in enumerate(group):add(name+' '+str(j+1),o,'silver')
        export_stl(mount*Compound(children=group),tmp/'render'/(name.split()[0]+'.stl'),tolerance=.025,angular_tolerance=.11)
    add('Pi 5 board reference',pcb,'darkgreen',mesh='board')
    add('Display reference',glass,'dimgray')
    add('Mic reference',mic,'dimgray')
    overall=Compound(children=components,label='Mona stereo CRT')
    print('Envelope',overall.bounding_box())
    export_step(overall,out/'CAD'/'Mona stereo - enclosure assembly.step')
if __name__=='__main__':
    if 'verify' in sys.argv:verify()
    if 'export' in sys.argv:assemble()
