from pathlib import Path
import numpy as np, pickle, math
from scipy.spatial import cKDTree
folder=Path('gridtrim/01')
layers=pickle.load(open(folder/'layers.pkl','rb'))
def points(rows):
    pts=[]
    for x,y,u,v,*_ in rows:
        n=1+math.ceil(math.hypot(u-x,v-y)*18)
        pts.extend(zip(np.linspace(x,u,n),np.linspace(y,v,n)))
    return np.array(pts)
bridges=[r for r in layers[62.72] if r[4]=='Overhang wall' and abs(r[0]-r[2])>60]
assert len(bridges)==2
dist=cKDTree(points(r for r in layers[62.43] if r[4]=='Support interface')).query(points(bridges))[0]
print('Longest XY distance to support interface under top edge, mm',round(dist.max(),3))
assert dist.max()<.45
# Reuse the original validation of oriented meshes and G-code.
import hashlib,zipfile,json,re,trimesh,shutil
dest=Path(__file__).resolve().parents[3]/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Edge to edge'
lines=['Edge to edge • 3.5-inch LCD','P2S • 0.4 mm • PLA Basic • Textured PEI','']
for mode in ('00','01'):
    q=Path('trim' if mode=='00' else 'gridtrim')
    plate=q/mode
    assert (plate/'coverage.ok').stat().st_mtime>=(plate/'shell.gcode').stat().st_mtime
    stl=next((dest/'Print').glob(mode+' *.stl'))
    p=dest/stl.with_suffix('.3mf').name
    with zipfile.ZipFile(plate/'ready.3mf') as z:
        assert z.testzip() is None
        s=json.loads(z.read('Metadata/project_settings.config'))
        g=z.read('Metadata/plate_1.gcode')
        assert g==(plate/'shell.gcode').read_bytes()
        assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().lower().strip()
        assert s['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle' and s['raft_layers']=='0'
        assert s['enable_support']==('0' if mode=='00' else '1')
        assert s['support_on_build_plate_only']=='0'
        assert s['ironing_type']==('topmost' if mode=='02' else 'no ironing')
        assert s['layer_height']==('0.12' if mode=='01' else '0.16')
        m=trimesh.load_mesh(stl)
        assert m.is_volume and len(m.split(only_watertight=False))==1 and abs(m.bounds[0,2])<.01
        a=np.asarray(re.findall(rb'<vertex x="(.*?)" y="(.*?)" z="(.*?)"',z.read('3D/Objects/object_1.model')),float)
        a-= (a.max(axis=0)+a.min(axis=0))/2
        b=m.vertices-m.bounds.mean(axis=0)
        d=max(cKDTree(a).query(b)[0].max(),cKDTree(b).query(a)[0].max())
        assert d<.002,d
        if mode=='02':
            assert '576 total clearance checks' in (q/'verify.log').read_text()
            bores=(q/'bore.log').read_text()
            assert bores.count('n in bore 0 ')==4 and bores.count('support in hole 0\n')==6
        shutil.copyfile(plate/'ready.3mf',p)
        assert p.read_bytes()==(plate/'ready.3mf').read_bytes()
        shutil.copyfile(plate/'plate.png',dest/'Preview'/p.with_suffix('.png').name)
        lines.extend([p.name,g.splitlines()[2].decode().split('total estimated time: ')[1],g.splitlines()[6].decode()[2:],f'Maximum vertex discrepancy {d:.6f} mm', '3MF SHA-256 '+hashlib.sha256(p.read_bytes()).hexdigest(),''])
        print(mode,'OK',round(d,7),s['curr_bed_type'],m.extents,flush=True)
    check=(plate/'check.log').read_text()
    assert 'orphans 0' in check and 'worst []' in check
    lines.append('Raster check found no isolated regions or long unsupported runs.')
lines.extend(['',Path('trim/cad.log').read_text(),f'Maximum XY distance to the support interface below the long upper lip {dist.max():.3f} mm.','Display geometry inferred from the photographed jig. Physical fit requires the slip-in check.'])
(dest/'CAD'/'Checks.txt').write_text('\n'.join(lines)+'\n')
