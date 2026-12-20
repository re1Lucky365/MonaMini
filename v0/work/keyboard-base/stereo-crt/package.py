from pathlib import Path
import re,json,sys,os,shutil,hashlib,zipfile
from html.parser import HTMLParser
w=Path(__file__).resolve().parent
cad=w.parent
out=Path(os.environ['dest']); tmp=Path(sys.argv[1]);source=out/'Source'
source.mkdir(exist_ok=True)
for sub,names in [('tall-crt',['pod','trim','ring','badge','lock']),('integrated-crt',['floor','keyboard'])]:
    dest=source/'checks'/sub;dest.mkdir(parents=True,exist_ok=True)
    for nm in names:shutil.copyfile(cad/'checks'/sub/(nm+'.brep'),dest/(nm+'.brep'))
for n in ['build','assembly']:
    t=(w/(n+'.py')).read_text().replace('base=Path(__file__).resolve().parents[1]','base=Path(__file__).resolve().parent').replace("out=parent/'outputs/Mona 3.5-inch retro case/Mona - stereo CRT'","out=base.parent/'Rebuild'")
    (source/(n+'.py')).write_text(t)
shutil.copyfile(cad/'landscape.py',source/'landscape.py')
(source/'Readme.md').write_text("""# Mona stereo enclosure

The two new parts replace the old one-speaker cup and Pi carrier. Use the STEP files directly in CAD or edit the dimensions in build.py. PX and PY are the distances between mounting holes, not the box dimensions. The test and production posts share the same functions. Keep the reference speaker geometry in sync with measured changes to the ears. See Start here.html in the kit for assembly.

The optional rebuild uses Python 3.12, build123d 0.14.0, trimesh and numpy. Run from this Source folder. Rebuild writes new geometry to a separate Rebuild folder. Slice the resulting STL files after edits. The original 3MF files do not update automatically.

    python3 build.py ./scratch
    python3 assembly.py ./scratch verify export

The STEP assembly contains the actual printed enclosure parts plus simplified hardware references for packaging. Electronics, the flex of the leads, key mechanisms and speaker membranes are not detailed production models. Moving the camera or rotating the entire STEP does not change fit. Speaker circles face the inside of the grilles, with the flat side towards the Pi.

## Physical checks

The intended speaker centre spacing is 90 by 36 mm. This uses nominal dimensions from Waveshare and the two orthogonal views of a similar part in the build guide. It assumes a 10 mm recess from the acoustic face to the ear, a 2 mm flange, approximately 6.1 mm through holes and a 21.1 mm body. The four-post test is the first physical check. A blind pilot measures 3.4 mm nominal diameter and 12.2 mm depth. M4 threads need to be cut in the printed material. The screw head must have sufficient bearing on the ear. The housing uses the original M2.5 fittings.
""")
log='MONA STEREO  /  CAD AND SLICE CHECKS\n\n'+(tmp/'check2.log').read_text()+(tmp/'export2.log').read_text()+(tmp/'validate.log').read_text()+'\n'
for n in ['01','02','03']:
    r=json.loads((tmp/'qa'/n/'result.json').read_text())['sliced_plates'][0]
    log+=f"{r['objects'][0]['name']}    {r['total_predication']/60:.1f} min   {r['filaments'][0]['total_used_g']:.2f} g\n"
(source/'Checks.txt').write_text(log+'\nDigital checks only. The physical mount and finished print still need testing.\n')
reuse=out/'Reuse - original case'
reuse.mkdir(exist_ok=True)
with zipfile.ZipFile(out.parent/'Mona - integrated CRT keyboard/Matched enclosure STLs.zip') as z:
    for path in z.namelist():
        if path.endswith('.stl') and Path(path).name not in ['Rear speaker cup.stl','Pi carrier.stl']:
            tgt=reuse/path;tgt.parent.mkdir(exist_ok=True)
            if path.endswith('02 Inset floor - no Pico posts.stl'):shutil.copyfile(out.parent/'Mona - integrated CRT keyboard'/tgt.name,tgt)
            else:tgt.write_bytes(z.read(path))
with zipfile.ZipFile(out.parent/'Mona - tapered pink keycaps - STLs.zip') as z:
    dest=reuse/'Keycaps';dest.mkdir(exist_ok=True)
    for path in z.namelist():
        if path.endswith('.stl'):(dest/Path(path).name).write_bytes(z.read(path))
    assert len(list(dest.glob('*.stl')))==8
(reuse/'Keyboard assembly.txt').write_text((out.parent/'Mona - integrated CRT keyboard/Assembly.txt').read_text().split('Upper housing')[0].replace('Use “Keyboard bottom plate - no Pico posts.3mf” to print it on its own. ','').replace('The eight staggered switches and caps, left D-shaft knob, inset floor and upper housing are reusable.','Keep the eight keys, left knob, floor and front housing.').split('“Test the integrated cradle.3mf”')[0].split('Printing and reuse')[0]+'\nThe keyboard uses four M3 × 10 mm screws for its inset floor and two M2 × 6 mm screws with thin washers for the encoder. See Start here.html for the stereo housing.\n')
class H(HTMLParser):
    def handle_starttag(self,t,attr):
        for k,url in attr:
            if k in ('src','href') and not url.startswith('https'):assert (out/url).is_file(),url
H().feed((out/'Start here.html').read_text())
zfile=out.parent/'Mona - stereo CRT kit.zip'
files=[p for p in out.rglob('*') if p.is_file() and not p.name.startswith('.') and '__pycache__' not in p.parts]
with zipfile.ZipFile(zfile,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files):z.write(p,p.relative_to(out.parent))
with zipfile.ZipFile(zfile) as z:
    assert z.testzip() is None and len(z.namelist())==len(files)
    assert not any(n.endswith(('/Rear speaker cup.stl','/Pi carrier.stl')) for n in z.namelist())
    print(len(files),'files, ZIP verified',zfile.stat().st_size)
