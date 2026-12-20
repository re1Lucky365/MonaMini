from assembly import *
import assembly
def test():
    guard=cable(2.4)
    for n in (-1,1):
        real=speakers[(n+1)//2]
        # Bounding box of speaker with two lips, including the rounded dome.
        clear(('box',n),body,real)
        clear(('slide',n),body,rail(n,25.6,46.70,-51.75,48.25,-125,-34.55))
        clear(('cone motion',n),body,rail(n,46.7,48.5,-41.,37.8,-125,-35.))
        lane=rail(n,18.5,43.95,-58.55,-51.75,-109,-34.55)
        for element,thing in enumerate([body,guard,carrier,*head_screws,keyboard_rise]):
            clear(('wire passage',n,element),thing,lane)
        clear(('lower lead in place',n),panel,rail(n,18.5,43.95,-58.55,-51.75,-80.,-34.55))
        clear(('side lead',n),body,rail(n,22.,35.5,-58.3,-41.6,-98,-35.).cut(rail(n,25.4,35.6,-51.75,-41.,-105,-34.)))
        for i,obj in enumerate([panel,carrier,keyboard_rise,guard,*head_screws,*cover_screws]):
            clear(('installed',n,i),obj,real)
        clear(('power while sliding',n),guard,rail(n,25.60,46.70,-51.75,48.25,-122,-34.55))
    assert len(top_centers)==15 and len(rearfix)==4
    for dist in top_centers:
        vent=Pos(0,Y+48.5,0)*extrude(Plane.XZ*Pos(X+dist,SZ)*SlotOverall(WIDE-.1,2.7,rotation=90),amount=14,dir=(0,1,0))
        clear(('open top slot',dist),body,vent)
    print('slides tested',flush=True)
    for j,obj in enumerate([panel,carrier,glass,pcb,keyboard_rise,ring,badge,guard,elbow,plug,*head_screws,*cover_screws]):
        clear(('housing',j),body,obj)
    for j,obj in enumerate([panel,carrier,pcb,glass,keyboard_rise,*cover_screws,*head_screws]):
        clear(('power',j),guard,obj)
    for j,obj in enumerate([*cover_screws,guard]):
        clear(('panel',j),panel,obj)
    print('housing tested',flush=True)
    for a,b in combinations([carrier,glass,pcb,keyboard_elbow,plug,elbow],2):clear('board',a,b)
    for k in (0,2,10,30):
        clear(('dock',k),keyboard,dock*Pos(0,k,0)*tilt_pose*body)
    for t in (0,16,34,68):clear(('sliding latch',t),body,shoe*Pos(t,-26,0)*lock)
    for j,obj in enumerate([body,carrier]):
        clear(('harness',j),obj,box(-63,-47,-94,-10,-25.4,-12.6))
        clear(('turn',j),obj,box(-60,-48,-43.8,-35.6,-32.5,-17))
        clear(('turn2',j),obj,box(-54,-22,-46.8,-37.5,-32.5,-26.3))
        clear(('board stack',j),obj,shift*box(-46.5,38.5,-28,28,-25.2,-2.4))
    for group,a,b,depth in [(fasteners,-30.7,-28.3,10.7),(rearfix,-81.55,LID_Z,12.05)]:
        for x,y in group:
            for obj in [body,carrier,panel] if group is rearfix else [body,carrier]:
                clear('driver',obj,cy(x,y,-119,a-.05,2.84))
                clear('clearance bore',obj,cy(x,y,a-.01,b,1.499))
            clear('pilot',body,cy(x,y,b-.05,b+depth-.001,1.499))
    for t in (1.,4.,20.,60.):
        clear('cover path',Pos(0,0,-t)*panel,guard)
        for speaker1 in speakers: clear('lid vs speaker',Pos(0,0,-t)*panel,speaker1)
    clear('screen centre',ring,rr(WINDOW_X,WINDOW_Y,2.93,10.,71.28,47.48,1.75))
    print('Total',assembly.count,'failed',len(failures),flush=True)
    assert not failures
test()
