"""Check two 3.6 mm lead bundles from the keyboard opening to the lower tracks.
The last bend and position of the speaker pigtail depend on the real driver.
"""
from assembly import *
import assembly
routes=[
[(-56.,-84.,-19.),(-56.,-49.,-19.),(-56.,-37.7,-19.),(-50.,-37.7,-29.),(-39.,-37.7,-29.),(-34.,-37.7,-29.),(-31.,-41.,-38.),(-31.,-48.9,-43.),(-40.,-49.,-48.),(-40.,-49.,-67.)],
[(-50.8,-84.,-19.),(-50.8,-54.,-19.),(-50.8,-43.,-19.),(-45.,-43.,-29.),(-35.,-43.,-29.),(7.,-43.,-29.),(14.,-43.,-29.),(14.,-43.,-38.),(14.,-49.,-43.),(22.,-49.,-49.),(22.,-49.,-67.)]]
paths=[]
for j,points in enumerate(routes):
    edges=[]
    if j==0:
        order=[(0,1),(1,2,3,4),(4,5,6,7),(7,8,9)]
    else:
        order=[(0,1),(1,2,3,4),(4,5),(5,6,7,8),(8,9,10)]
    for inds in order:
        pts=[points[i] for i in inds]
        edges.append(Edge.make_line(*pts) if len(pts)==2 else Edge.make_bezier(*pts))
    # Check the swept clearance for each section independently.
    for i,seg in enumerate(edges):
        v=sweep(Plane(origin=seg@0,z_dir=seg%0)*Circle(1.8),path=seg)
        assert v.is_valid
        for k,ob in enumerate([body,carrier,panel,keyboard_rise,wire,shoe*Pos(0,-26,0)*lock,*speakers,*head_screws,*cover_screws,*(paths if j else [])]):
            clear(('lead',j,'leg',i,'obstacle',k),ob,v)
        if j==0:paths.append(v)
print(assembly.count,'checks,',len(failures),'failed')
assert not failures
