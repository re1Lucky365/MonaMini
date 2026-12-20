from pathlib import Path
import sys,json, math,re
import trimesh
import numpy as np
for a in sys.argv[2:]:
    d=Path(sys.argv[1])/'finish'/a
    obj=json.loads((d/'result.json').read_text())['sliced_plates'][0]
    bb=obj['objects'][0]['bbox']
    shell=trimesh.load_mesh(next(d.glob('*.stl')))
    assert np.max(abs(shell.extents-[bb[k] for k in ['width','depth','height']]))<.01
    v=shell.vertices.copy()
    v+=np.array([bb[k] for k in ['x','y','z']])-v.min(axis=0)
    theta=math.radians(float(a.split('_')[0]))
    ny,nz=-math.sin(theta),math.cos(theta)
    yaw=float(a)==90.
    plane=v[:,0] if yaw else v[:,1]*ny+v[:,2]*nz
    top=max(plane)
    front=v[plane>=top-.0005]
    assert len(front)>50 and min(front[:,2])>1
    print('Orientation',a,'front height range',np.round([min(front[:,2]),max(front[:,2])],2),'mm. First layer geometric contact area',round(float(shell.area_faces[shell.triangles[:,:,2].max(axis=1)<0.001].sum()),2),'mm2',flush=True)
    print('min',round(obj['total_predication']/60,1),'total grams',round(obj['filaments'][0]['total_used_g'],2),'support grams',round(obj['filaments'][0]['total_used_g']-obj['filaments'][0]['main_used_g'],2),'warnings',repr(obj['warning_message']),flush=True)
    z=0;maxdot=-1e5;maxz=0;f='';highest=0;first=set(); count=0; support=False
    axis=' X' if yaw else ' Y'
    for line in (d/'job.gcode').open():
        if line.startswith('; Z_HEIGHT: '):z=float(line[12:]);support=False
        elif line.startswith('; FEATURE: '):
            f=line[11:].strip()
            support=f.startswith('Support')
        elif z and line.startswith(('G1 ','G2 ','G3 ')) and ' E' in line and axis in line:
            if z<0.21:first.add(f)
            if support:
                count+=1
                yd=float(line.split(axis)[1].split()[0])
                maxdot=max(maxdot,yd if yaw else ny*yd+nz*z)
                highest=max(z,highest)
    assert count
    if yaw: assert top-maxdot>1. and 'Brim' in first and 'Bottom surface' in first
    print('Features on bed',sorted(first),'maximum support Z',round(highest,3),'closest support endpoint behind front plane',round(top-maxdot,3),'mm',flush=True)
