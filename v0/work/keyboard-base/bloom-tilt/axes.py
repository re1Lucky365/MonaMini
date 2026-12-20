"""Compare surface angles and check the four seats in the final G-code."""
import numpy as np, pickle, sys, math, pathlib
d=pickle.load(open(pathlib.Path(sys.argv[1])/'layers.pkl','rb'))
centres=np.array([(-38.5,-29.5),(-45.5,41),(36.5,-29),(36.5,41)])
for deg in (0,10,20,30,45,90,180):
    c=math.cos(math.radians(deg)); s=math.sin(math.radians(deg))
    heights=centres[:,1]*s
    print('Off face by',deg,'degrees. Height spread across a seat and between centres',round(abs(s)*8.4,3),round(np.ptp(heights),3),'mm. Seat vertical normal',round(c,3))
zs=[]
features=set()
for u,v in centres:
    x=137.5+u;y=125.8325-v
    lands=[]
    for z,paths in d.items():
        if z<32 or z>39:continue
        f=[p for p in paths if (p[0]-x)**2+(p[1]-y)**2<4.1**2 and not p[4].startswith('Support')]
        if f:lands.append((z,f))
    z,f=lands[-1]
    a=np.array([(p[0]-x,p[1]-y) for p in f if p[4]=='Outer wall'])
    r=np.linalg.norm(a,axis=1)
    print('Seat',u,v,'final layer',z,'radius range, nozzle path',r.min(),r.max(), sorted(set(p[4] for p in f)))
    assert 1.58<r.min()<1.9 and 3.85<r.max()<4.13
    zs.append(z)
assert np.ptp(zs)<1e-4
print('All seats terminate on exactly one layer')
