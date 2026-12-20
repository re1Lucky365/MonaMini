"""Current P2S plate coordinates. Check sampled support paths for the 22° version."""
import numpy as np,pickle,sys
F=pickle.load(open(sys.argv[1]+'/layers.pkl','rb'))
s=np.array([(a-137.5,125.8325-b,8.6-z) for z,d in F.items() for a,b,c,e,f,*_ in d if f.startswith("Support") and z>1.3])
x,y,z=s.T
cs=np.cos(np.deg2rad(14));sn=np.sin(np.deg2rad(14))
yk=-51.2+cs*(y+56)+sn*(z+22)
zk=-22-sn*(y+56)+cs*(z+22)
for name,mask in [('pin',(x>-30)&(x<36)&(yk>-57.76)&(yk<-53.84)&(zk>-24.85)&(zk<-19.15)),('pegs',((np.abs(x+23)<4)|(np.abs(x-19)<4))&(yk>-61.8)&(yk<-48.85)&(zk>-29.2)&(zk<-14.8)),('channels',(np.abs(x+9.5)<34.6)&(np.abs(x+9.5)>12)&(z<-35)&(y<-44)&(y>-52.35)),('inside shell',(abs(x+9.5)<50)&(abs(y-6)<50)&(z<-10))]:
 print(name,mask.sum())
 if mask.any():print(s[mask].min(axis=0),s[mask].max(axis=0))
 if name in ('pin','pegs'):assert not mask.any()
inside=sum((((x-u)**2+(y-v)**2 < 1.50**2)&(z<-17.60)&(z>-29)).sum() for u,v in [(-45.5,41),(-38.5,-29.5),(36.5,41),(36.5,-29)])
print('support in post bores',inside)
assert inside==0
