"""Make a stand-alone repair plate for the Classic Four speaker grille.
Run with python3 grille_repair.py [--slice] on a Mac with Bambu Studio.
Distances are in mm. X runs from the display towards the open back.
"""
import argparse
from collections import Counter
from math import hypot
from pathlib import Path
import struct

BASE = Path(__file__).resolve().parents[1]
OUT = BASE.parents[1] / 'outputs/Mona - Current/Grille repair'
# In build.py the slot centre is Z=-57.05. u = -57.05 - Z.
# Widths of the two ruled lofts in make_shell(), divided by two.
SECTIONS = ((-24.25,59.75,62.90), (3.95,54.80,57.90),
            (10.95,54.60,57.60), (22.10,54.60,57.60))
WEB = round(4.65 - 2.85, 2)
# Allow stock on both broken ends. Keep the two changes in slope fixed.
LENGTHS = (30.0, 34.6, 37.0, 38.4, 38.4, 38.4)
TIP = 6.4

def radii(u):
    for (a,ia,oa), (b,ib,ob) in zip(SECTIONS, SECTIONS[1:]):
        if a <= u <= b:
            f = (u-a)/(b-a)
            return ia+f*(ib-ia), oa+f*(ob-oa)
    raise ValueError(u)

def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))

def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))

def strip(left, right, x, y):
    stations = [left]+[s[0] for s in SECTIONS if left<s[0]<right]+[right]
    verts = []
    for u in stations:
        inside,outside = radii(u)
        # Put the exterior on the front perimeter, away from the rear seam.
        low,high = y+57.6-outside,y+57.6-inside
        verts.extend((x+u-(left+right)/2, v, z)
                     for v,z in [(low,0),(high,0),(high,WEB),(low,WEB)])
    end = len(verts)-4
    faces = [(0,3,2,1),(end,end+1,end+2,end+3)]
    for i in range(0,end,4):
        for j in range(4):
            a,b = i+j, i+(j+1)%4
            faces.append((a,b,b+4,a+4))
    edges = Counter()
    volume = 0
    triangles = []
    for a,b,c,d in faces:
        for tri in ((a,b,c),(a,c,d)):
            edges.update(zip(tri,tri[1:]+tri[:1]))
            p,q,r = (verts[i] for i in tri)
            n = cross(sub(q,p),sub(r,p))
            mag = hypot(*n)
            assert mag > 1e-8
            volume += sum(i*j for i,j in zip(p,n))/6
            triangles.append(struct.pack('<12fH', *(i/mag for i in n), *p,*q,*r,0))
    assert all(edges[a,b] == edges[b,a] == 1 for a,b in edges)
    assert 2.99*WEB*(right-left) < volume < 3.16*WEB*(right-left)
    return triangles

def build():
    parts = [strip(-L/2,L/2,0,30-i*10) for i,L in enumerate(LENGTHS)]
    parts.extend(strip(12,12+TIP,x,-31) for x in (-7,7))
    facets = b''.join(t for part in parts for t in part)
    OUT.mkdir(parents=True,exist_ok=True)
    stl = OUT / 'Mona - grille repair bars.stl'
    stl.write_bytes(struct.pack('<80sI',b'Mona Classic Four - six bars and two tips, mm',len(facets)//50)+facets)
    print(stl, len(parts), 'solid parts')
    return stl

def slice_plate(stl):
    from zipfile import ZipFile
    from tempfile import TemporaryDirectory
    import hashlib, json, subprocess, shutil

    preset = BASE/'checks/tall-crt/Cream monitor shell and bezel'
    process = json.loads((BASE/'bloom-rear-power/assets/process.json').read_text())
    settings = dict(layer_height='0.1', initial_layer_print_height='0.2',
                    initial_layer_speed=['22']*3, outer_wall_speed=['30']*3,
                    outer_wall_acceleration=['1200']*3, top_surface_speed=['30']*3,
                    wall_loops='3', bottom_shell_layers='9', top_shell_layers='9',
                    enable_support='0', brim_type='no_brim', raft_layers='0',
                    ironing_type='no ironing', seam_position='back')
    process.update(settings)
    cli = '/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
    with TemporaryDirectory(prefix='mona-grille-') as folder:
        q = Path(folder)
        (q/'process.json').write_text(json.dumps(process))
        target = stl.with_suffix('.3mf')
        cmd = [cli,'--datadir',str(q/'config'),'--load-settings',
               str(preset/'machine.json')+';'+str(q/'process.json'),
               '--load-filaments',str(preset/'filament.json'),'--filament-colour','#F5DEB8',
               '--orient','0','--arrange','1','--slice','0','--outputdir',str(q),
               '--export-3mf',target.name,str(stl.resolve())]
        run = subprocess.run(cmd,cwd=q,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if run.returncode:
            raise RuntimeError(run.stdout[-2500:].decode(errors='replace'))
        result = json.loads((q/'result.json').read_text())
        assert not result['return_code'] and len(result['sliced_plates'])==1
        plate = result['sliced_plates'][0]
        print(plate['warning_message'], plate['filaments'], plate['total_predication'])
        assert len(plate['objects'])==1
        with ZipFile(q/target.name) as src, ZipFile(q/'ready.3mf','w') as dst:
            for member in src.infolist():
                data = src.read(member)
                if member.filename=='Metadata/project_settings.config':
                    cfg = json.loads(data)
                    keys = set(settings) | {'bridge_speed','elefant_foot_compensation'}
                    cfg['different_settings_to_system'][0] = ';'.join(sorted(keys & set(cfg)))
                    data = json.dumps(cfg,indent=4).encode()
                dst.writestr(member,data)
        with ZipFile(q/'ready.3mf') as z:
            assert z.testzip() is None
            cfg = json.loads(z.read('Metadata/project_settings.config'))
            assert cfg['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle'
            for k in ['layer_height','enable_support','brim_type','raft_layers','wall_loops']:
                assert cfg[k]==settings[k], (k,cfg[k])
            g = z.read('Metadata/plate_1.gcode')
            assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
            assert b'; FEATURE: Support' not in g
            print(g[:380].decode())
        shutil.copyfile(q/'ready.3mf',target)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--slice',action='store_true')
    args = parser.parse_args()
    stl = build()
    if args.slice:
        slice_plate(stl)
