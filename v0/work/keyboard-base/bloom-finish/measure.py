"""Optical offsets in the 83.5 x 54.4 mm throat. Check active limits in both axes."""
from PIL import Image
import os,numpy as np
a=np.asarray(Image.open(os.environ['PHOTO']),dtype=np.int16)
def inspect(img, start, slices, lo,hi,mm):
    readings=[]
    for at in slices:
        d=np.median(img[at-4:at+5],axis=0)
        r,g,b=d.T
        screen=np.where((b-r>83)&(b>126)&(np.arange(len(b))>lo)&(np.arange(len(b))<hi))[0]
        if not len(screen):continue
        pink=np.where((r>38)&(r-b>-30)&(r>g+4))[0]
        inner1=max(pink[pink<lo+32])
        inner2=min(pink[pink>hi-34])
        readings.append([inner1,screen[0],screen[-1],inner2])
    vec=np.array(readings)
    print(np.round(vec[::10],1).tolist())
    px1,px2,px3,px4=np.median(vec,axis=0)
    scale=mm/(px4-px1)
    print('limits',px1,px2,px3,px4,'scale',round(scale,5),'size',round((px3-px2)*scale,2),'shift',round((px3+px2-px4-px1)*scale/2,3))
inspect(a,0,range(1670,2310,10),700,2100,83.5)
inspect(a.transpose(1,0,2),1,range(911,1930,10),1510,2432,54.4)
