from pathlib import Path
import numpy as np, pickle, math
from scipy.spatial import cKDTree
folder=Path('qa/03')
layers=pickle.load(open(folder/'layers.pkl','rb'))
def points(rows):
    pts=[]
    for x,y,u,v,*_ in rows:
        n=1+math.ceil(math.hypot(u-x,v-y)*18)
        pts.extend(zip(np.linspace(x,u,n),np.linspace(y,v,n)))
    return np.array(pts)
bridges=[r for r in layers[60.32] if r[4]=='Overhang wall' and abs(r[0]-r[2])>60]
assert len(bridges)==2
dist=cKDTree(points(r for r in layers[60.03] if r[4]=='Support interface')).query(points(bridges))[0]
print('Longest XY distance to support interface under top edge, mm',round(dist.max(),3))
assert dist.max()<.45
