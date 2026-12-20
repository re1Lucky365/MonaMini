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
            for i in range(n): yield (a+(c-a)*i/n-135.85,b+(e-b)*i/n-128.14246,z-84.6)
 s=np.array(list(samples(lambda f:f.startswith("Support"))))
 x,y,z=s.T
 cs=np.cos(np.deg2rad(14));sn=np.sin(np.deg2rad(14))
 yk=-51.2+cs*(y+56)+sn*(z+22)
 zk=-22-sn*(y+56)+cs*(z+22)
 for name,mask in [('pin outside open peg entries',(np.abs(x+23)>4.1)&(np.abs(x-19)>4.1)&(x>-30)&(x<36)&(yk>-57.76)&(yk<-53.84)&(zk>-24.85)&(zk<-19.15)),('pegs',((np.abs(x+23)<4)|(np.abs(x-19)<4))&(yk>-61.8)&(yk<-48.85)&(zk>-29.2)&(zk<-14.8)),('channels',(np.abs(x+9.5)<43.95)&(np.abs(x+9.5)>18.5)&(z<-34.55)&(y<-45.75)&(y>-52.55))]:
    print(name,mask.sum())
    if mask.any():print(s[mask].min(axis=0),s[mask].max(axis=0))
 for u,v in [*[(u,v) for u in [-60.5,41.5] for v in [51.6,-39.6]],(-9.5,54.25),(-9.5,-42.25),(-47.75,45.20),(-40.75,-25.30),(34.25,45.20),(34.25,-24.80)]:
    r=(x-u)**2+(y-v)**2
    if v in [51.6,-39.6,54.25,-42.25]:
        print("cover",u,v,"support in hole",np.count_nonzero((r<1.5**2)&(z>-80.05)&(z<-68)))
        continue
    print('seat',u,v,'n in bore',np.count_nonzero((r<1.5**2)&(z>-28.3)&(z<-17.6)),'last support Z',np.max(z[r<4.2**2])+84.6, 'seat interface points',np.count_nonzero((r<4.2**2)&(z>-28.9)&(z<-28.3)))
