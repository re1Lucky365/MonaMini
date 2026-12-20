"""Read final carrier layers to check each actual Pi seat."""
import numpy as np,sys,pickle
from pathlib import Path
F=pickle.load(open(Path(sys.argv[1])/'layers.pkl','rb'))
# B carrier = 92.5 x 81, exactly centered about X = -4.25, Y = 6 in the assembly.
lands=[]
for x in (-28.,30.):
    for y in (-18.1,30.9):
        hits=[]
        for z,d in F.items():
            if z<8:continue
            a=np.array([(u-132.25-x,v-122.-y) for u,v,p,q,f,*_ in d if f=='Outer wall' and (u-132.25-x)**2+(v-122.-y)**2 < 3.21**2])
            if len(a):hits.append((z,np.linalg.norm(a,axis=1)))
        z,r=hits[-1]
        assert 2.75<max(r)<3.15
        print('Pi seat',x,y,round(z,3),'mm, path radius',round(max(r),3))
        lands.append(z)
assert np.ptp(lands)<.001
