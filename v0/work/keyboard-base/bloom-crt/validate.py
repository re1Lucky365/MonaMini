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
