"""Verify the one-piece printed joint and motion using the actual revised BReps."""
from build123d import Pos,import_brep
from build_base import c,qa,head,monitor_qa,previous_qa
def volume(s):
    return sum(p.volume for p in s.solids()) if s is not None else 0.
def clear(label,one,two):
    v=volume(one.intersect(two))
    assert v<.02,(label,v)
def material(label,part,probe):
    v=volume(part.intersect(probe))
    assert v>probe.volume-.015,(label,v,probe.volume)
base=import_brep(qa/'keyboard.brep')
assert base.is_valid and len(base.solids())==1
lower=c.PANEL.inverse()*base
upper=head*import_brep(monitor_qa/'pod.brep')
key=import_brep(monitor_qa/'lock.brep')
clear('upper seated in cradle',lower,upper)
clear('latch home',lower,key)
# Near the top straight wall, 0.45 mm separates the housing and the mating lip.
material('right side of monitor foot',upper,c.box(32.2,32.48,-34.4,-34.15,-11.9,-10.1))
gap=c.box(32.51,32.94,-34.4,-34.15,-11.9,-10.1)
for part in (upper,lower): clear('radial running gap',part,gap)
material('right side of socket',lower,c.box(33.,33.5,-34.4,-34.15,-11.9,-10.1))
# Repeat on the full, uninterrupted front edge. Probe the actual nested bearing faces.
for x in (-57.,-17.,18.):
    clear('front lip clearance',lower,c.box(x,x+1,-34.4,-34.15,-4.99,-4.56))
    for part,y0,y1 in [(lower,-36.,-35.81),(upper,-35.79,-35.6)]:
        material(f'resting face {x}, {y0}',part,c.box(x,x+1,y0,y1,-11.4,-10.4))
for x in (-23.,19.):
    material('tongue and root connected',lower,c.box(x-1,x+1,-42.,-32.1,-27.7,-26.4))
    probe=Pos(0,1.5,0)*key & c.box(x-3,x+3,-29.,-25.,-24.4,-19.6)
    assert volume(lower.intersect(probe))>12,('positive lock at tongue',x)
for lift in (.2,1.5,4.,8.,14.,30.):
    clear('straight lift out',lower,Pos(0,lift,0)*upper)
    clear('lowering upper socket over keys',Pos(0,-lift,0)*lower,upper)
for dx in (0.,2.,6.,13.,28.,45.,67.):
    clear('latch sweep past cradle',lower,Pos(dx,0,0)*key)
clear('finger clearance below pull tab',lower,c.box(34.6,44.2,-32.9,-31.5,-27.8,-16.4))
clear('through route to Pi',lower,c.box(-63.,-47.,-68.,-27.,-25.4,-12.6))
for x in (-30.,12.):
    for z in (-31.,-13.):
        material('old screw hole replaced by integrated support',lower,c.disk_y(x,z,-37.8,-36.,1.1))
print('PASS single solid, continuous seating, both lugs carry the lock, radial gap, release motion and wiring.',flush=True)
floor=import_brep(qa/'floor.brep')
old_floor=import_brep(previous_qa/'floor.brep')
removed=(old_floor-floor).solids()
assert len(removed)==5
for x in (-72.,-25.4):
    for y in (68.3,79.7):
        expected=c.cylinder(x,y,3.4,8.5,2.25)-c.cylinder(x,y,3.5,8.7,.8)
        match, = [piece for piece in removed if volume(piece.intersect(expected))>.02]
        assert volume(match-expected)+volume(expected-match)<.001
        material('solid flat plate under former post',floor,c.cylinder(x,y,.75,3.4,2.25))
bridge=c.box(-42.,-32.,57.,62.,3.4,7.2)-c.box(-39.7,-34.3,56.,63.,3.3,6.)
match, = [piece for piece in removed if volume(piece.intersect(bridge))>.02]
assert volume(match-bridge)+volume(bridge-match)<.001
material('solid plate under former cable tie',floor,c.box(-42.,-32.,57.,62.,.75,3.4))
assert volume(floor-old_floor)<.001
for z in (0.,-1.,-3.,-9.): clear('inset cover',base,Pos(0,0,z)*floor)
reference=import_brep(previous_qa/'shell.brep')
# All surfaces in the switch, encoder and inner-front compartment are identical.
for label,region in [('switches, encoder, support seat',c.box(-79,61,2.,48.,12.,60.)),
                     ('bottom screw hardware',c.box(-79,61,1.1,115.,-.1,10.7))]:
    before=reference & region
    after=base & region
    assert volume(before-after)<.02,(label,'removed')
    assert volume(after-before)<.02,(label,'added')
for y,shift in [(17.,15.),(36.05,11.)]:
    for n in (-1.5,-.5,.5,1.5):
        x=c.MID+shift+n*22.
        for w,z0,z1 in [(18.5,.25,18.),(14.09,-5.6,1.),(14.6,-13.6,-5.6)]:
            probe=c.DECK*c.box(x-w/2,x+w/2,y-w/2,y+w/2,z0,z1)
            for part in [base,c.PANEL*upper]: clear('key, clip or solder space',part,probe)
for p in [c.box(-74,-23,63.5,84.5,8.5,9.5),c.box(-100,-74.4,67.4,80.6,7.5,14.7)]:
    clear('Pico and plug',base,p)
print('PASS inset floor insertion, Pico, eight key travels, switch clip ledges and existing encoder geometry.',flush=True)
