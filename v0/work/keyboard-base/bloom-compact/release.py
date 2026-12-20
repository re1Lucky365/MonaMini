"""Match plate meshes against exported STL files, and check the included toolpath."""
from pathlib import Path
from scipy.spatial import cKDTree
import hashlib, json, shutil, zipfile, re
import numpy as np, trimesh, sys

dest=Path(__file__).resolve().parents[3]/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Compact'
lines=['Mona • 22° fixed tilt','P2S • 0.4 mm • PLA Basic • Textured PEI','']
for mode in ['00','01','02'][:int(sys.argv[1])]:
    q=Path('qa')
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
        assert s['enable_support']=='1'
        assert s['support_on_build_plate_only']=='0'
        assert s['ironing_type']==('topmost' if mode=='02' else 'no ironing')
        assert s['layer_height']==('0.2' if mode=='00' else '0.16')
        m=trimesh.load_mesh(stl)
        assert m.is_volume and len(m.split(only_watertight=False))==1 and abs(m.bounds[0,2])<.01
        a=np.asarray(re.findall(rb'<vertex x="(.*?)" y="(.*?)" z="(.*?)"',z.read('3D/Objects/object_1.model')),float)
        a-= (a.max(axis=0)+a.min(axis=0))/2
        b=m.vertices-m.bounds.mean(axis=0)
        d=max(cKDTree(a).query(b)[0].max(),cKDTree(b).query(a)[0].max())
        assert d<.002,d
        if mode=='02':
            assert 'Total 218 failed 0' in Path('check.log').read_text()
            bores=(q/'bore.log').read_text()
            assert bores.count('n in bore 0 ')==4 and bores.count('support in hole 0\n')==6
        shutil.copyfile(plate/'ready.3mf',p)
        assert p.read_bytes()==(plate/'ready.3mf').read_bytes()
        shutil.copyfile(plate/'plate.png',dest/'Preview'/p.with_suffix('.png').name)
        lines.extend([p.name,g.splitlines()[2].decode().split('total estimated time: ')[1],g.splitlines()[6].decode()[2:],f'Maximum vertex discrepancy {d:.6f} mm', '3MF SHA-256 '+hashlib.sha256(p.read_bytes()).hexdigest(),''])
        print(mode,'OK',round(d,7),s['curr_bed_type'],m.extents,flush=True)
if sys.argv[1]=='3':
    assert 'FAIL' not in Path('travel.log').read_text() and 'travel 92' in Path('travel.log').read_text()
    lines.extend(['Assembly checks',Path('check.log').read_text(),'Additional carrier travel checks in mm from seated position',Path('travel.log').read_text(),'Lead bundle route check',Path('leads.log').read_text(),'Toolpath checks',*(t for t in bores.splitlines() if t.startswith(('cover','seat'))),'No disconnected islands found on the three plates in a 6 px/mm raster check of model extrusions against the previous layer and support paths. Ironing excluded. Physical fit, thermal behaviour and surface quality still need a test print.'])
    (dest/'CAD'/'Print checks.txt').write_text('\n'.join(lines)+'\n')

    assert '182 checks, 0 failed' in Path('leads.log').read_text()
    for sub,ext in [('', '.3mf'),('Print','.stl'),('CAD','.step'),('Preview','.png')]:
        old=dest.parent/'Edge to edge'/sub/('01 Pink bezel - edge to edge'+ext)
        new=dest/sub/('03 Pink bezel - edge to edge'+ext)
        shutil.copyfile(old,new)
        assert new.read_bytes()==old.read_bytes()
        if ext=='.3mf':
            with zipfile.ZipFile(new) as z:
                assert z.testzip() is None
                g=z.read('Metadata/plate_1.gcode')
                assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().lower().strip()
                print('03',g.splitlines()[2],g.splitlines()[6])
    assert Path('qa/data/ring.brep').read_bytes()==Path('../bloom-finish/trim/data/ring.brep').read_bytes()
