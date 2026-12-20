from pathlib import Path
import numpy as np, trimesh, re, zipfile, json,os
kit=Path(os.environ['kit'])
centres=[(x,y) for x in [-18.5,39.5] for y in [-24.1,24.9]]
allmeans=[]
for k,offset in zip('ABC',(.06,.12,.18)):
    fn=kit/'Print'/('03 Pi carrier - full posts '+k)
    m=trimesh.load_mesh(str(fn)+'.stl')
    assert m.is_volume and m.body_count==1 and np.allclose(m.extents,[103,81,9.5],atol=.001)
    a=m.vertices
    print(k,'one watertight solid',m.extents.round(3),'mm')
    maj=1.25+offset
    minor=maj-5*np.sqrt(3)*.45/16
    for h in (2.5,5.35,6.7,9.45):
        c=trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,h]).reshape(-1,3)
        for x,y in centres:
            r=np.hypot(c[:,0]-x,c[:,1]-y)
            assert (r<3.201).sum()>50
            outer=r[(r>2.)&(r<4.)]
            assert len(outer)>50 and np.allclose(outer,3.2,atol=.004),[outer.min(),outer.max()]
    for x,y in centres:
        r=np.hypot(a[:,0]-x,a[:,1]-y)
        inside=r[(a[:,2]>2.5)&(a[:,2]<8.8)&(r<1.8)]
        assert abs(inside.min()-minor)<.005 and abs(inside.max()-maj)<.005
        assert abs(a[r<1.7,2].min()-1.4)<.001
        ring=a[np.abs(r-3.2)<.001,2]
        assert np.isclose(ring.max(),9.5) and np.isclose(ring.min(),2.4)
    with zipfile.ZipFile(str(fn)+'.3mf') as f:
        g=f.read('Metadata/plate_1.gcode').decode()
        settings=json.loads(f.read('Metadata/project_settings.config'))
        assert settings['enable_support']=='0' and settings['layer_height']=='0.08' and f.testzip()==None
    data=g.split('; Z_HEIGHT: ')[1:]
    xy=[];previous=''
    for layer in data:
        z=float(layer.splitlines()[0])
        features=layer.split("; FEATURE: ")
        inherited=previous
        if len(features)>1:previous=features[-1].splitlines()[0]
        if inherited=="Outer wall":layer="; FEATURE: Outer wall\n"+layer
        if not (2.9<z<8.83):continue
        v=np.array([(float(x)-128,float(y)-128) for s in layer.split('; FEATURE: Outer wall')[1:] for x,y in re.findall('^G1 X([.0-9]+) Y([.0-9]+) E[.0-9]',s.split('; FEATURE:')[0],re.M)])
        xy.append((z,v))
    avgs=[]
    for x,y in centres:
        angles=[];means=[];zs=[]
        for z,v in xy:
            v=v-[x,y]
            rad=np.linalg.norm(v,axis=1)
            keep=(rad>minor+.07)&(rad<maj+.32)
            assert keep.sum()>=10,(x,y,z,keep.sum())
            u=rad[keep];theta=np.arctan2(v[keep,1],v[keep,0])
            angles.append(np.angle(np.sum((u-u.mean())*np.exp(1j*theta))))
            means.append(u.mean());zs.append(z)
        coeff=np.polyfit(zs,np.unwrap(angles),1)
        pitch=2*np.pi/coeff[0]
        print(f'    x {x:5.1f}, y {y:5.1f}   OD 6.40   height 7.10   core {minor*2:.3f}   pitch {pitch:.4f} mm from {len(zs)} layers')
        assert abs(pitch-.45)<.008
        avgs.append(np.mean(means))
    allmeans.append(avgs)
assert np.min(np.diff(allmeans,axis=0))>.035
print('All three variants match the M2.5 test series. Physical fit depends on printer, screw and material.')
