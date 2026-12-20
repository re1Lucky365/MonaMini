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
# Read back both flanks from the physical print mesh. The print pose rotates
# about X and drops the flat front face to z=0. Inspect each slot's real bounds.
mesh=trimesh.load_mesh(next((out/'Print').glob('02 *.stl')))
pts=np.array(mesh.vertices)*[1,-1,-1]+np.array([X,.9,7.6])
# Recover the Y translation from the actual lower foot and upper edge.
pts[:,1]+=Y+119.2/2-pts[:,1].max()
for s in [-1,1]:
    spans=[]
    for k in range(-8,9):
        y=Y+k*PITCH
        subset=pts[(s*(pts[:,0]-X)>53.93)&(np.abs(pts[:,1]-y)<=1.431)&(np.abs(pts[:,2]-SZ)<20.05)]
        w=np.ptp(subset[:,2])
        assert abs(w-slot_length(k))<.018,(s,k,w,slot_length(k))
        assert abs(subset[:,2].min()+subset[:,2].max()-2*SZ)<.01
        assert abs(np.ptp(subset[:,1])-SLIT)<.01
        spans.append(float(w))
    assert np.allclose(spans,spans[::-1],atol=.01)
    assert np.allclose(spans[4:13],[39.]*9,atol=.018)
    assert all(x+.01>=y for x,y in zip(spans[8:],spans[9:]))
    print('Left' if s<0 else 'Right','slot widths in print STL, mm', [round(q,2) for q in spans])
print('One oblong per flank. Nine slots span the full 39 mm, centred. Both ends round off monotonically.',assembly.count,'additional LCD checks.')
