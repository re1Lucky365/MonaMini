"""Verify the screen test against production surfaces in case coordinates, in mm."""
from assembly import *
import assembly
sample=get('test')
# Common portion of the bezel throat, shell shelf and pocket.
clip=box(X-45.3,X+45.3,Y-30.55,Y+30.55,1.2,4.7)
same=(body & clip) + (ring & clip)
section=sample & clip
for diff in (same-section,section-same):
    vol=sum(q.volume for q in diff.solids())
    assert abs(vol)<0.001,vol
print('Identical pocket, seat and LCD aperture in the 90.6 by 61.1 mm cutaway.')
for x,y in fasteners:
    clear('fixture pilot',sample,cy(x,y,-28.4,-17.61,1.045))
    assert abs((sample & cy(x,y,-28.3,-28.25,3.)).volume-(3**2-1.05**2)*np.pi*.05)<.0001
    assert abs((body & cy(x,y,-28.3,-28.25,3.)).volume-(3**2-1.05**2)*np.pi*.05)<.0001
    clear('fixture carrier hole',carrier,cy(x,y,-34,-28.31,1.25))
print('Four production M2.5 support seats, pilots and matching carrier at Z -28.3 confirmed.')
for v in (pcb,*spacers,glass,carrier,shift*box(-46.5,38.5,-28,28,-25.2,-2.4)):
    for t in (0,1,4,12,18,24,29,34,45):clear('test fixture loading',sample,Pos(0,0,-t)*v)
for name,v in landscape.port_probes(SimpleNamespace(box=box)):
    clear(name,sample,shift*v)
clear('screen active pixels',sample,box(X-37,X+37,Y-25,Y+25,2.975,14))
print('Glass, carrier, Pi, port access and central screen opening checked. Nominal glass gap at lip, mm',round(sample.distance_to(glass),3))
assert abs(sample.distance_to(glass)-1.2)<.005
# Test both acoustic apertures on each flank and a solid land halfway between them.
for s in [-1,1]:
    for v in [-20.9,20.9]:
        for k in [-14.42,-8.66,-2.9,2.9,8.66,14.42]:
            clear('speaker air gap',body,box(*sorted([X+s*53.1,X+s*67]),Y+v+k-.94,Y+v+k+.94,SZ-6,SZ+6))
        for k in range(-2,3):
            rib=body & box(*sorted([X+s*53.1,X+s*67]),Y+v+k*5.8-.57,Y+v+k*5.8+.57,SZ-4,SZ+4)
            assert rib.volume>10
    assert (body & box(*sorted([X+s*53.1,X+s*67]),Y-.5,Y+.5,SZ-5,SZ+5)).volume>29
print('Four elliptical recesses centred over the speaker circles. Five inset guard ribs and six through paths in each. Fit checks',assembly.count)
