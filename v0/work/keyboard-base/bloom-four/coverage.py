from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,sys,pickle,collections,math,itertools
def fill(A,a,res=6,b=5):
 d=ImageDraw.Draw(A)
 for x,y,x1,y1,*f in a:
  d.line((round(res*(x-50)),round(res*(y-50)),round(res*(x1-50)),round(res*(y1-50))),fill=1,width=b)
  if b>=3:  # Draw end caps even when both ends round to the same pixel.
   for u,v in ((x,y),(x1,y1)):
    i,j=round(res*(u-50)),round(res*(v-50)); w=b//2
    d.ellipse((i-w,j-w,i+w,j+w),fill=1)
def model(a):return [i for i in a if not i[4].startswith(('Ironing','Support','Brim','Skirt','Custom','Wipe'))]
def check(k):
 d=pickle.load(open(Path(k)/'layers.pkl','rb'))
 print(k,flush=True)
 if (Path(k)/'guarded.3mf').is_file():
  from vent_supports import check_paths
  check_paths(d)
 model_d={z:model(a) for z,a in d.items() if model(a)}
 support_d={z:[t for t in a if t[4].startswith('Support')] for z,a in d.items()}
 longs=[];orphans=[]
 skip=0
 for (z0,A),(z,B) in itertools.pairwise(model_d.items()):
  if z<=skip:continue
  a=Image.new('L',(936,936))
  fill(a,A,b=5)
  for h in support_d:
   if .1<z-h<.385: fill(a,support_d[h],b=5)
  b=Image.new('L',a.size)
  fill(b,B,b=3)
  # Check each connected model island is supported by the previous model layer or interface.
  import scipy.ndimage as nd
  bm=np.asarray(b);am=np.asarray(a)
  groups,n=nd.label(bm,np.ones((3,3)))
  ok=np.bincount(groups.flatten(),weights=am.flatten(),minlength=n+1)
  sizes=np.bincount(groups.flatten())
  for idx in 1+np.where(ok[1:]==0)[0]:
   ij=np.argwhere(groups==idx)
   orphans.append((z,sizes[idx],(ij[:,::-1].min(axis=0)/6+50).tolist(),(ij[:,::-1].max(axis=0)/6+50).tolist()))
  # Longest path segment away from either base. Includes cutouts internal to infill.
  lines=[v for v in B if ('Bridge' in v[4] or v[4]=='Overhang wall') and math.hypot(v[2]-v[0],v[3]-v[1])>=2.]
  if not lines: continue
  for x,y,u,v,f,*_ in lines:
   n=1+int(math.hypot(u-x,v-y)*6);ii=np.rint(np.linspace((x-50)*6,(u-50)*6,n)).astype(int);jj=np.rint(np.linspace((y-50)*6,(v-50)*6,n)).astype(int)
   notheld=am[jj,ii]==0
   if not notheld.any():continue
   e=np.where(np.diff(np.r_[False,notheld,False]))[0].reshape(-1,2)
   j,l=max(e.tolist(),key=lambda p:p[1]-p[0])
   longs.append(((l-j)/6,z,f,round(ii[j]/6+50,3),round(jj[j]/6+50,3)))
 print('orphans',len(orphans),sorted(orphans,key=lambda t:-t[1])[:6],flush=True)
 print('worst',sorted(longs,reverse=True)[:3],flush=True)
 assert not orphans, 'unsupported islands'
 (Path(k)/'coverage.ok').write_text('No unsupported islands in the current slice')
for k in sys.argv[1:]:check(k)
