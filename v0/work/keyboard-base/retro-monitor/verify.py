"""Check the dock, detachable head, retained LCD stack and all connector paths."""
from build123d import Pos, import_brep, Rot
from retro_housing import c,qa,keyboard_qa,head,shell_pose,landscape,slot
from itertools import combinations
def volume(shape):
    return sum(s.volume for s in shape.solids()) if shape is not None else 0.
def clear(label,a,b):
    interference=volume(a.intersect(b))
    assert interference<.025,(label,round(interference,3))
def engages(label,a,b,minimum):
    v=volume(a.intersect(b))
    assert v>minimum,(label,v)
parts={name:import_brep(qa/(name+'.brep')) for name in ('pod','trim','ring','badge','lock','dock')}
_,_,carrier,holes=c.make_monitor()
rear,carrier=landscape.make_rear(c,carrier)
parts.update(lid=carrier,rear=rear)
placed={name:(piece if name in ('lock','dock') else head*piece) for name,piece in parts.items()}
base=c.PANEL.inverse()*import_brep(keyboard_qa/'shell.brep')
floor=c.PANEL.inverse()*import_brep(keyboard_qa/'floor.brep')
for name,piece in placed.items():
    clear('keyboard shell / '+name,base,piece)
    clear('inset floor / '+name,floor,piece)
for (a,s1),(b,s2) in combinations(placed.items(),2):
    clear(a+' / '+b,s1,s2)
print('Static assembly and lower case clearance passed.',flush=True)
dock,lock,upper=placed['dock'],placed['lock'],placed['pod']
# Two ties fit the existing four holes. Verify the flat plastic strap and cross-over path.
for x in (-30.,12.):
    for z in (-31.,-13.):
        strap=c.box(x-1.25,x+1.25,-65,-36.,z-.55,z+.55)
        for label,part in [('keyboard',base),('dock',dock),('upper',upper)]:
            clear('strap leg '+label,part,strap)
    cross=c.box(x-1.25,x+1.25,-37.17,-36.05,-31.,-13.)
    for part in (dock,upper):
        clear('strap top channel',part,cross)
# Test seating and pull away with the latch out, allowing margin for a straight lift.
for dy in (.2,3.,7.,12.7,24.):
    clear('lifting head past dock',Pos(0,dy,0)*upper,dock)
    clear('lifting head past base',Pos(0,dy,0)*upper,base)
# The solid pin must prevent the head lifting by 1.5 mm in the locked position.
engages('two tongues stop vertical removal',Pos(0,1.5,0)*lock,dock,20.)
# Core translates freely, the spring nose intentionally flexes against the side wall.
nose=c.box(23.45,28.,-31.55,-28.05,-19.51,-18.5)
core=lock-nose
for x in (0.,1.,3.,5.,8.,17.,26.,44.,59.,68.):
    for label,part in [('upper',upper),('dock',dock),('keyboard',base)]:
        clear('latch withdrawal '+label,Pos(x,0,0)*core,part)
engages('retention bump catches pocket edge',Pos(4.,0,0)*lock,upper,.08)
bundle=c.box(-61.,-49.,-63.,20.,-23.,-15.)
for name,piece in [('base',base),('dock',dock),('latch',lock),('tower',upper)]:
    clear('concealed cable route '+name,bundle,piece)
print('Two tie paths, both dock tongues, latch locking, release, anti-creep bump and wiring passed.',flush=True)
for name,probe in landscape.port_probes(c):
    for part in (upper,placed['trim'],placed['rear'],placed['lid'],dock,lock):
        clear(name,head*probe,part)
inside = {
    '3.5 inch LCD':c.rounded(86.,57.,1.,c.LCD_X,c.LCD_Y,-2.4,-1.2),
    'Pi GPIO display stack':c.box(-46.5,38.5,-28.,28.,c.PI_UNDER,-2.4),
    'USB mic':c.box(-67.5,-49.5,-12.,10.,c.PI_UNDER+.8,c.PI_UNDER+18.8),
    'MAX98357A':c.box(-61.,-41.,5.,23.,-50.5,-36.5),
    'Waveshare speaker':c.box(c.MID-50,c.MID+50,-22.5,22.5,-79.3,-58.3)}
for name,env in inside.items():
    for part in placed.values():
        clear(name,head*env,part)
for x,y in holes:
    spacer=c.cylinder(x,y,c.PI_UNDER-3,c.PI_UNDER,3.2)-c.cylinder(x,y,c.PI_UNDER-4,c.PI_UNDER+1,1.4)
    for part in placed.values():
        clear('Pi spacer',head*spacer,part)
print('Pi, landscape screen, mic, speaker, amp and connector envelopes passed.',flush=True)
