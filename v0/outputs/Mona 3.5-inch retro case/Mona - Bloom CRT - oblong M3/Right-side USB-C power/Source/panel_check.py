from assembly import *
from vents import *
for name,p in zip(choices,(panel,get('option1'),get('option2'))):
    for ob in [body,*speakers,*frames,*cover_screws,*screws]:
        clear(('cover',name),p,ob)
    for x,y in rearfix:
        clear('head recess',p,cy(x,y,-85.5,-82.251,3.14))
        clear('shank',p,cy(x,y,-82.26,-80.75,1.74))
        clear('pilot',body,cy(x,y,-80.76,-68.26,1.24))
        # Verify remaining screw seat, pilot sides and blind end.
        washer=cy(x,y,-82.249,-80.751,2.74)-cy(x,y,-82.25,-80.75,1.76)
        assert abs((p & washer).volume-washer.volume)<.001
        shoulder=cy(x,y,-80.74,-68.26,2.57)-cy(x,y,-80.75,-68.25,1.26)
        assert abs((body & shoulder).volume-shoulder.volume)<.001
        plug=cy(x,y,-68.24,-67.3,1.3)
        assert abs((body & plug).volume-plug.volume)<.001
    print(name,'six 6.30 x 3.25 mm recesses, 3.50 mm through holes, 1.50 mm seats and 2.50 x 12.50 mm blind pilots checked.')
print('M3 x 12 socket-head reference seated 0.25 mm below back. 10.50 mm thread engagement, 2 mm nominal end clearance.')
