"""Locate the opening and lit area on the user's physical check print. Analyse pixels read-only."""
import os,numpy as np
from PIL import Image
photo=np.asarray(Image.open(os.environ['PHOTO'])).transpose(1,0,2)[:,::-1]
# Each edge is searched locally. Median profiles suppress the pixel grid and small text.
def edge(a,at,lo,hi,c,sign):
 if a.shape[0]>3000 and lo>1400:
    # Stay within the dark footer edge or the first plastic edge. The
    # previous fixture's bevel makes a second bright line farther down.
    expected=round((1514-.033*at) if c==2 else (1551-.04*at))
    lo,hi=expected-7,expected+7
 q=np.median(a[at-6:at+7,lo-5:hi+5,c],axis=0)
 g=(q[6:]-q[:-6])*sign
 k=np.argmax(g)
 return k+lo-2, g[k]
fits={}
for key,src,inds,bounds in (
 ('left',photo,range(750,1340,3),[(1195,1252,0,-1),(1275,1321,2,1)]),
 ('right',photo,range(752,1340,3),[(2476,2518,0,1),(2450,2484,1,-1)]),
 ('top',photo.transpose(1,0,2),range(1370,2340,4),[(585,650,0,-1),(641,698,2,1)]),
 ('bottom',photo.transpose(1,0,2),range(1370,2340,4),[(1452,1505,0,1),(1420,1477,2,-1)])):
 for tag,b in zip(['rim','lit'],bounds):
    values=np.array([edge(src,ix,*b) for ix in inds])
    u,t=np.array(inds),values[:,0]
    sel=values[:,1]>22
    for cut in (9,5,3,2.5):
        m,n=np.polyfit(u[sel],t[sel],1)
        sel=(abs(u*m+n-t)<cut)&(values[:,1]>22)
    fits[tag,key]=np.array([1,-m,-n] if key in ('left','right') else [-m,1,-n])
    print(key,tag,len(u[sel]),round(m,4),round(n,2))
def corners(tag):
 out=[]
 for j in ('top','bottom'):
  for i in ('left','right'):
   v=np.cross(fits[tag,i],fits[tag,j])
   out.append(v/v[2])
 return np.array(out)
rim=corners('rim')
lit=corners('lit')
M=[];b=[]
for (x,y,_),(u,v) in zip(rim,[(-38.8,26.7),(38.8,26.7),(-38.8,-26.7),(38.8,-26.7)]):
 M+=[[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]
 b+=[u,v]
H=np.r_[np.linalg.solve(M,b),1].reshape(3,3)
p=lit@H.T
mm=p[:,:2]/p[:,2:]
print('aperture px',rim[:,:2].round(1),'lit px',lit[:,:2].round(1),'lit mm',mm.round(3),'centre',mm.mean(0).round(3))
print("minimum w,h",mm[1::2,0].min()-mm[::2,0].max(),mm[:2,1].min()-mm[2:,1].max())
