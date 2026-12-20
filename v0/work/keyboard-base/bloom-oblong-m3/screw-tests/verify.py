from pathlib import Path
import numpy as np, trimesh, re, zipfile, json,os
kit=Path(os.environ['kit'])
m=trimesh.load_mesh(kit/'Mona - screw fit tests.stl')
assert m.is_volume and m.euler_number==-16 and m.body_count==1
print("Single sealed mesh with nine bores.",m.extents.round(2))
with zipfile.ZipFile(kit/'Mona - screw fit tests.3mf') as f:
 g=f.read('Metadata/plate_1.gcode').decode()
 c=json.loads(f.read('Metadata/project_settings.config'))
 assert c['enable_support']=='0' and c['layer_height']=='0.08'
 data=g.split('; Z_HEIGHT: ')[1:]
 xy=[];previous=""
 for layer in data:
    z=float(layer.splitlines()[0])
    features=layer.split("; FEATURE: ")
    inherited=previous
    if len(features)>1:previous=features[-1].splitlines()[0]
    if inherited=="Outer wall":layer="; FEATURE: Outer wall\n"+layer
    if not (.84<z<3.19):continue
    v=np.array([(float(x)-128,float(y)-128) for s in layer.split('; FEATURE: Outer wall')[1:] for x,y in re.findall('^G1 X([.0-9]+) Y([.0-9]+) E[.0-9]',s.split('; FEATURE:')[0],re.M)])
    xy.append((z,v))
 for y,d,p,delta in [(8.5,2.5,.45,.06),(-3.5,3,.50,.08),(-15.5,4,.70,.1)]:
    avgs=[]
    for idx,x in enumerate([-5,8,21]):
        a=m.vertices
        r=np.hypot(a[:,0]-x,a[:,1]-y)
        region=r[(a[:,2]>0.75)&(a[:,2]<3.2)&(r<d/2+.4)]
        major=d/2+delta+idx*.06;minor=major-5*np.sqrt(3)*p/16
        assert abs(region.max()-major)<.005 and abs(region.min()-minor)<.005
        angles=[];means=[];zs=[]
        for z,v in xy:
            v=v-[x,y]
            rad=np.linalg.norm(v,axis=1)
            keep=(rad>minor+.07)&(rad<major+.32)
            assert keep.sum()>=10,(x,y,z,keep.sum())
            u=rad[keep];theta=np.arctan2(v[keep,1],v[keep,0])
            angles.append(np.angle(np.sum((u-u.mean())*np.exp(1j*theta))))
            means.append(u.mean());zs.append(z)
        coeff=np.polyfit(zs,np.unwrap(angles),1)
        ratio=2*np.pi/coeff[0]
        print(f'M{d} {"ABC"[idx]}  CAD core {minor*2:.3f} mm  /  sliced pitch {ratio:.4f} mm  /  {len(zs)} layers checked')
        assert abs(ratio-p)<.008
        avgs.append(np.mean(means))
    assert np.min(np.diff(avgs))>.035
print('All nine thread paths verified. Physical fit needs a screw test.')
