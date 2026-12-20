import os,sys
from pathlib import Path
from build123d import import_step
import trimesh, numpy as np
from zipfile import ZipFile
import hashlib,json
from xml.etree import ElementTree as ET
o=Path(os.environ['dest'])
for fp in sorted((o/'CAD').glob('*.step')):
    a=import_step(fp)
    n=len(a.solids())
    print(fp.name,'solids',n,'valid',a.is_valid,flush=True)
    assert a.is_valid and (n>30 if 'assembly' in fp.stem else n==1)
    if not fp.name.startswith('0'):continue
    stl=o/'Print'/(fp.stem+'.stl')
    m=trimesh.load_mesh(stl)
    assert m.is_volume and m.body_count==1 and abs(a.volume-m.volume)/a.volume <0.001
    with ZipFile(stl.with_suffix('.3mf')) as z:
        p=z.read('Metadata/plate_1.gcode')
        assert hashlib.md5(p).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
        assert (b'; FEATURE: Support' in p)==(fp.stem[:2]=='02')
        assert len(ET.fromstring(z.read('3D/3dmodel.model')).findall('.//{*}build/{*}item'))==1
        print('STL solid, STEP volume, single-object plate and G-code checksum verified.',flush=True)
packed=next((o/'Print').glob('00 Screen*.3mf'))
with ZipFile(packed) as z:
    assert z.testzip() is None
    cfg=json.loads(z.read('Metadata/project_settings.config'))
    assert cfg['enable_support']=='0' and cfg['layer_height']=='0.16'
    assert len(ET.fromstring(z.read('3D/3dmodel.model')).findall('.//{*}build/{*}item'))==6
    p=z.read('Metadata/plate_1.gcode')
    assert hashlib.md5(p).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
    assert b'; FEATURE: Support' not in p
    # Bambu reports the transformed bounding box of the original AABB. A rotated
    # cylindrical spacer can thus appear too large. Measure the actual mesh.
    build=ET.fromstring(z.read('3D/3dmodel.model'))
    dims=[]
    for el in build.findall('.//{*}build/{*}item'):
        idx=el.get('objectid')
        comp=build.find('.//{*}object[@id="'+idx+'"]/{*}components/{*}component')
        filename=next(v.lstrip('/') for k,v in comp.attrib.items() if k.endswith('}path'))
        verts=ET.fromstring(z.read(filename)).findall('.//{*}vertex')
        pts=np.array([[float(v.get(k)) for k in 'xyz'] for v in verts])
        for tf in [comp,el]:
            matrix=np.array(list(map(float,tf.get('transform').split()))).reshape(4,3)
            assert np.allclose(matrix[:3].T@matrix[:3],np.eye(3),atol=1e-6)
            pts=pts@matrix[:3]+matrix[-1]
        assert abs(pts[:,2].min())<.001
        dims.append(sorted(np.ptp(pts,axis=0)))
assert np.allclose(sorted(dims),sorted([[33,80,101.5],[6.5,81,103]]+[[3,6.4,6.4]]*4),atol=.025),dims
print('Combined screen test verified. Fit frame, production Pi carrier and four 3 mm spacers. Six separate parts, 1:1 dimensions, support-free.')
