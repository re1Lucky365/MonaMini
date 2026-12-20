from assembly import *
from wire_slot import cut, W, end
import assembly
# The entire 7.5 mm wide swept strip covers the travel from the rear
# edge, through the bends and into the existing vertical passage.
travel=cut(3.75,-36.,-90.,False)
for tag,part in [('shell',body),('carrier',carrier),('latch',Pos(0,-26,0)*lock)]:
    clear('travel '+tag,part,travel)
old=import_brep(Path(__file__).resolve().parent/'assets/slot-baseline.brep')
assert sum(s.volume for s in old.intersect(travel).solids())>500
print('PASS entry and both curved transitions. 7.5 mm wide continuous probe. Old shell blocked the path.')
print('Net shell material change',round(body.volume-old.volume,2),'mm3. Opening',W,'mouth',W+6,'rear centre',end)
# Check actual cradle entry and latch, with the wires parked in the forward throat.
kb=mount.inverse()*keyboard
harness=box(-54,-46.3,-88,-36,-24.8,-15.7)
for label,item in [('keyboard',kb),('carrier',carrier),('body',body),('floor',mount.inverse()*floor),('orange latch',Pos(0,-26,0)*lock)]:
    clear(label,harness,item)
for d in [0,2,6,11,17,25]:
    clear('lowering into cradle',kb,Pos(0,d,0)*body)
    clear('harness during lowering',harness,Pos(0,d,0)*body)
print('PASS old keyboard mouth, lowered shell, latch and cable parking.')
# Clear the whole wire path before the rear cover and speaker units go home.
# Verify the latch shoulders, both rail runners against the unmodified shell.
for n in (-1,1):
    for yy in [-45.,56.]:
        for xx in (n*47.5,n*53.3):
            part=box(X+xx-.7,X+xx+.7,yy-3,yy+3,-80.6,-33.5)
            assert abs(sum(s.volume for s in old.intersect(part).solids())-sum(s.volume for s in body.intersect(part).solids()))<.001
print('PASS both runner pairs unchanged.')
# Cable pairs are modelled as 3.2 mm across. Route below the driver lips
# and across the space between the speakers. Check with actual M4 C frames.
def tube(a,b,r):
    d=Vector(b)-Vector(a)
    return Plane(origin=a,z_dir=d)*Cylinder(r,d.length,align=(Align.CENTER,Align.CENTER,Align.MIN))
leads=[
[(-52.2,-80,-20),(-52.2,-46,-20),(-52.2,-42.7,-21.3),(-52.2,-41.8,-25),(-51,-42,-30),(-49,-45.9,-34),(-47,-46.5,-39),(-44.1,-46.5,-44.8),(-42.4,-46.1,-46.3),(-41.35,-45.8,-46.95),(-41.35,-44,-46.95)],
[(-48.2,-80,-20),(-48.2,-43,-20),(-48,-39,-23),(-45,-38,-27),(-40,-38,-29),(-32,-38,-31),(-28,-38,-35),(-24,-38,-51),(-18,-38,-58),(-6,-38,-60),(6,-38,-61),(10,-41,-63),(13,-46,-65),(17,-46.5,-67),(20.7,-46.5,-68.95),(22.35,-45.9,-68.95),(22.35,-44,-68.95)]]
for n,pts in enumerate(leads):
    length=0
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        length+=(Vector(a)-Vector(b)).length
        envelope=tube(a,b,1.6)
        for k,part in enumerate([body,kb,carrier,*frames,*speakers,panel,*head_screws,*cover_screws,*screws,Pos(0,-26,0)*lock]):
            clear(('wire',n,i,k),part,envelope)
    print('PASS wire',n,'approx length above cradle',round(length-18.2,1),'mm')
print('All slot checks passed',assembly.count)
