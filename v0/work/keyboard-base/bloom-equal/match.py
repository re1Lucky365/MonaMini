"""Compare assembled render meshes and the P2S print packets with each single-part STEP."""
from build import *
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import hashlib, re,zipfile
pose=json.loads((tmp/'render/pose.json').read_text())
for p in sorted(out.glob('*.3mf')):
    mode=p.name[:2]
    with zipfile.ZipFile(p) as z:
        assert not z.testzip()
        g=z.read('Metadata/plate_1.gcode')
        assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
        print(p.name, g.splitlines()[2].decode().split('total estimated time: ')[-1],g.splitlines()[6].decode()[2:])
        m=trimesh.load_mesh(out/'Print'/p.with_suffix('.stl').name)
        assert m.is_volume and len(m.split(only_watertight=False))==1
        a=np.asarray(re.findall(rb'<vertex x="(.*?)" y="(.*?)" z="(.*?)"',z.read('3D/Objects/object_1.model')),float)
        a-= (a.max(axis=0)+a.min(axis=0))/2
        b=m.vertices-m.bounds.mean(axis=0)
        delta=max(cKDTree(a).query(b)[0].max(),cKDTree(b).query(a)[0].max())
        assert delta<.002,delta
    step=import_step(out/'CAD'/p.with_suffix('.step').name)
    assert step.is_valid and len(step.solids())==1
    view=trimesh.load_mesh(tmp/'render'/({'01':'Panel','02':'Shell','03':'Ring'}[mode]+'.stl'))
    rot=0 if mode=='02' else 90
    view.vertices=Rotation.from_euler('x',(-pose['angle']+rot),degrees=True).apply(view.vertices)
    size=np.array(list((Rot(X=rot)*step).bounding_box().size))
    print('Bambu vs print STL max deviation',round(delta,6),'mm. STEP dimensions in print orientation',size.round(3),flush=True)
    for mesh in [m,view]:
        assert max(abs(mesh.extents-size))<.08 and abs(mesh.volume/step.volume-1)<.0005
expected=out.parent/'Edge to edge'/'01 Pink bezel - edge to edge.3mf'
assert expected.read_bytes()==next(out.glob('03*.3mf')).read_bytes()
print('The original edge-to-edge trim and slide-in speaker back are reused.')
