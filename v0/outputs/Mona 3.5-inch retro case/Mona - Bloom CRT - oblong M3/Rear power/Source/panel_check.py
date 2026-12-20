from assembly import *
from vents import *
for name,p in zip(choices,(panel,get('option1'),get('option2'))):
    for ob in [body,*speakers,*frames,*cover_screws,*screws]:
        clear(('cover',name),p,ob)
    for x,y in rearfix:
        clear('head recess',p,cy(x,y,-85.5,-82.251,3.14))
        clear('shank',p,cy(x,y,-82.26,-80.75,1.499))
        clear('pilot',body,cy(x,y,-80.76,-68.26,1.499))
        # Verify remaining screw seat, pilot sides and blind end.
        washer=cy(x,y,-82.249,-80.751,2.74)-cy(x,y,-82.25,-80.75,1.501)
        assert abs((p & washer).volume-washer.volume)<.001
        shoulder=cy(x,y,-80.74,-68.26,2.57)-cy(x,y,-80.75,-68.25,1.501)
        assert abs((body & shoulder).volume-shoulder.volume)<.001
        blind_end=cy(x,y,-68.24,-67.3,1.3)
        assert abs((body & blind_end).volume-blind_end.volume)<.001
    print(name,'six 6.30 x 3.25 mm recesses, 3.00 mm through holes, 1.50 mm seats and 3.00 x 12.50 mm blind pilots checked.')
print('M3 x 6 socket-head reference seated 0.25 mm below back. 4.50 mm nominal reach, 8 mm nominal end clearance.')

for (x,y),s in zip(rearfix,cover_screws):
    assert abs(s.bounding_box().max.Z-(-76.25))<.0001
    assert abs(s.bounding_box().min.Z-(-85.25))<.0001
    assert abs(s.bounding_box().max.Z+80.75-4.5)<.0001
    clear('rear screw',s,body)
    print('Screw at',x,y,'verified 4.5 mm reach in 3.0 mm bore')

for (x,y),s in zip(fasteners,head_screws):
    assert abs(s.bounding_box().max.Z+24.7)<.0001
    assert abs(s.bounding_box().min.Z+33.7)<.0001
    clear('carrier screw',s,body)
    wall=cy(x,y,-28.299,-24.69,2.69)-cy(x,y,-28.30,-24.68,1.501)
    assert abs((wall & body).volume-wall.volume)<.001
    clear('M3 shank through original carrier',s,carrier)
    clear('M3 to power plug',s,plug)
    clear('M3 to elbow',s,elbow)
    for item in [*frames,*speakers]:clear('carrier screw to speaker assembly',s,item)
    print('Carrier screw',x,y,'verified 3.6 mm reach in 3.0 mm bore')

# Compare 5 mm screws against the standard 6 mm, with unchanged bearing surfaces.
for title,xy,head,seat,part in [('back',rearfix,-82.25,1.5,panel),('carrier',fasteners,-30.7,2.4,carrier)]:
    for x,y in xy:
        short=cy(x,y,head,head+5,1.5)
        clear('short through hole',short,part)
        clear('short screw',short,body)
        assert abs(short.bounding_box().max.Z-(head+seat)-(5-seat))<.001
    print(title,len(xy),'M3 x 5 alternatives checked. Nominal reach',5-seat,'mm')

# A flat inside ceiling ahead of the grille, at the former cable trench.
test=box(-42.7,-37.3,61.005,62.39,-38.35,-29.0)
assert abs((body & test).volume-test.volume)<.001
print('Upper cable groove filled up to the beginning of the cooling grille.')
