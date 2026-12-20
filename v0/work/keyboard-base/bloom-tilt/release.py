"""Confirm printed parts match the current CAD exports and write a local verification record."""
import sys,hashlib,json,zipfile
from pathlib import Path
import numpy as np,trimesh,re
from scipy.spatial import cKDTree
q=Path(sys.argv[1]).resolve()
dest=Path(__file__).resolve().parents[3]/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt'
lines=['Mona • 22° fixed tilt','P2S • 0.4 mm • PLA Basic • Textured PEI','']
for p in sorted(dest.glob('0? *.3mf')):
    mode=p.name[:2]
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        s=json.loads(z.read('Metadata/project_settings.config'))
        g=z.read('Metadata/plate_1.gcode')
        assert g==(q/mode/'shell.gcode').read_bytes()
        assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().lower().strip()
        m=trimesh.load_mesh(dest/'Print'/(p.stem+'.stl'))
        assert m.is_volume
        a=np.asarray(re.findall(rb'<vertex x="(.*?)" y="(.*?)" z="(.*?)"',z.read('3D/Objects/object_1.model')),float)
        a-= (a.max(axis=0)+a.min(axis=0))/2
        b=m.vertices-m.bounds.mean(axis=0)
        d=max(cKDTree(a).query(b)[0].max(),cKDTree(b).query(a)[0].max())
        assert d<.002,d
        lines.extend([p.name,g.splitlines()[2].decode().split('total estimated time: ')[1],g.splitlines()[6].decode()[2:],f'Maximum vertex discrepancy {d:.6f} mm', '3MF SHA-256 '+hashlib.sha256(p.read_bytes()).hexdigest(),''])
        print(mode,'OK',round(d,7),flush=True)
assert all((q/m/"coverage.ok").is_file() and (q/m/"coverage.ok").stat().st_mtime>=(q/m/"shell.gcode").stat().st_mtime for m in ("00","01","02","03"))
if (q/'checklatest.log').is_file() and 'total clearance checks' in (q/'checklatest.log').read_text():
    lines.extend(['Assembly checks',(q/'checklatest.log').read_text(),'Support samples',(q/'support3.log').read_text(),'Post heights',(q/'postsB.log').read_text(),*(q/'axes.log').read_text().splitlines()[7:12],'','No disconnected model islands identified by the raster screen. This checks toolpaths, not physical fit or warping.'])
    (dest/'CAD'/'Print checks.txt').write_text('\n'.join(lines)+'\n')
