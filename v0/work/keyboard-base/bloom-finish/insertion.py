from assembly import *
# Straight axial insertion with a small sideways slide before the display reaches the posts.
ports=[shift*box(-49.5,-31.,-26.1,25.6,-23.6,-8.6),
           shift*box(-4.4,31.9,22.,29.2,-23.6,-20.1)]
for t in [26,24,23,22,21,20,19,18,17,16,15,14,13,12,11,10,9,6,4,1,35,45,52,60,70,85,95]:
    dx = -MX*max(0,min(1,(t-12)/13))
    for i,ob in enumerate([keyboard_rise,carrier,pcb,glass,elbow,plug,*ports]):
        try:clear(('insertion',i,t,dx),body,Pos(dx,0,-t)*ob)
        except AssertionError as e: print('FAIL',e,flush=True)
    print('travel',t,'offset',round(dx,2),flush=True)
