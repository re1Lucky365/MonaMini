import numpy as np,pickle,sys,math
from pathlib import Path
for root in sys.argv[1:]:
 print(root)
 F=pickle.load(open(root+'/02/layers.pkl','rb'))
 def samples(kind):
    for z,d in F.items():
        for a,b,c,e,f,*_ in d:
            if not kind(f):continue
            n=math.ceil(math.hypot(c-a,e-b)/.75)
            for i in range(n): yield (a+(c-a)*i/n-137.5,b+(e-b)*i/n-130.1675,z-86)
 s=np.array(list(samples(lambda f:f.startswith("Support"))))
 x,y,z=s.T
 cs=np.cos(np.deg2rad(14));sn=np.sin(np.deg2rad(14))
 yk=-51.2+cs*(y+56)+sn*(z+22)
 zk=-22-sn*(y+56)+cs*(z+22)
 for name,mask in [('pin outside open peg entries',(np.abs(x+23)>4.1)&(np.abs(x-19)>4.1)&(x>-30)&(x<36)&(yk>-57.76)&(yk<-53.84)&(zk>-24.85)&(zk<-19.15)),('pegs',((np.abs(x+23)<4)|(np.abs(x-19)<4))&(yk>-61.8)&(yk<-48.85)&(zk>-29.2)&(zk<-14.8)),('channels',(np.abs(x+9.5)<34.6)&(np.abs(x+9.5)>12)&(z<-35)&(y<-44)&(y>-52.35))]:
    print(name,mask.sum())
    if mask.any():print(s[mask].min(axis=0),s[mask].max(axis=0))
 for u,v in [*[(u,v) for u in [-49.25,-9.5,30.25] for v in [59.15,-47.15]],(-47.75,40),(-40.75,-30.5),(34.25,40),(34.25,-30)]:
    r=(x-u)**2+(y-v)**2
    if v in [59.15,-47.15]:
        print("cover",u,v,"support in hole",np.count_nonzero((r<1.5**2)&(z>-80.75)&(z<-68.25)))
        continue
    print('seat',u,v,'n in bore',np.count_nonzero((r<1.5**2)&(z>-28.3)&(z<-17.6)),'last support Z',np.max(z[r<4.2**2])+86, 'seat interface points',np.count_nonzero((r<4.2**2)&(z>-28.9)&(z<-28.3)))
