from pathlib import Path
import re, numpy as np, collections, pickle, os
from math import *
if __name__=="__main__":
 F=collections.defaultdict(list)
 x=y=0.;h=0.;f='';p=0;idx=0;time=0
 for l in open("shell.gcode"):
  if l.startswith('; Z_HEIGHT: '):h=float(l.split()[-1]);f='';continue
  if l.startswith('; FEATURE: '):f=l[11:].strip();continue
  if l.startswith('M73 P'):
   m=re.match(r'M73 P(\d+) R(\d+)',l)
   if m:p,time=map(int,m.groups())
  if l.startswith("M73 L"):idx=int(l.split()[1][1:])
  if h<0.01:continue
  if l.startswith(('G1 ','G0 ','G2 ','G3 ')) and (' X' in l or ' Y' in l):
   d={k:float(v) for k,v in re.findall(r'\b([XYEIJ])([-0-9.]+)',l.split(';')[0]) if v!='-'}
   xx=d.get('X',x);yy=d.get('Y',y)
   if f and d.get('E',0)>0 and (xx,yy)!=(x,y):
    if l[:2] in ('G2','G3') and ('I' in d or 'J' in d):
     x0=x+d.get('I',0);y0=y+d.get('J',0)
     r=hypot(y0-y,x0-x);a=atan2(y-y0,x-x0);b=atan2(yy-y0,xx-x0);t=1 if l[:2]=='G3' else -1
     diff=((b-a)*t)%(2*pi)*t;n=max(1,ceil(abs(diff)*r/.5))
     for i in range(1,n):
      u=a+diff*i/n;s=x0+r*cos(u);q=y0+r*sin(u)
      F[h].append((x,y,s,q,f,idx,p,time))
      x,y=s,q
    F[h].append((x,y,xx,yy,f,idx,p,time))
   x=xx;y=yy
 pickle.dump(F,open("layers.pkl","wb"))
