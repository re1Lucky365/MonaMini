from assembly import *
# Straight axial insertion with a small sideways slide before the display reaches the posts.
ports=[shift*box(-49.5,-31.,-26.1,25.6,-23.6,-8.6),
           shift*box(-4.4,31.9,22.,29.2,-23.6,-20.1)]
for t in [92,82,68,55,47,42,37,35,34,33,32.75,32.5,32,31.5,31.1,31,30.6,30.3,30,29,27,25,23,21,19,17,14,10,7,4,1,0]:
    dx = -MX*max(0,min(1,(t-12)/13))
    for i,ob in enumerate([keyboard_rise,carrier,pcb,glass,elbow,plug,*ports]):
        try:clear(('insertion',i,t,dx),body,Pos(dx,0,-t)*ob)
        except AssertionError as e: print('FAIL',e,flush=True)
    print('travel',t,'offset',round(dx,2),flush=True)
assert not failures
