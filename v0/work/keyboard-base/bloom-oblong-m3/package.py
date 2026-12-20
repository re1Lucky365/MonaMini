from pathlib import Path
import re,json,sys,os,shutil,hashlib,zipfile
from html.parser import HTMLParser
w=Path(__file__).resolve().parent
cad=w.parent
out=Path(os.environ['dest']); tmp=Path(sys.argv[1]);source=out/'Source'
source.mkdir(exist_ok=True)
for sub,names in [('tall-crt',['lock']),('integrated-crt',['floor','keyboard'])]:
    dest=source/'checks'/sub;dest.mkdir(parents=True,exist_ok=True)
    for nm in names:shutil.copyfile(cad/'checks'/sub/(nm+'.brep'),dest/(nm+'.brep'))
for n in ['build','assembly','connectors','fit_checks','vents','panel_check','pattern_check']:
    t=(w/(n+'.py')).read_text().replace('base=Path(__file__).resolve().parents[1]','base=Path(__file__).resolve().parent').replace("out=parent/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3'","out=base.parent/'Rebuild'")
    (source/(n+'.py')).write_text(t)
(source/'landscape.py').write_text('def port_probes(c):'+(cad/'landscape.py').read_text().split('def port_probes(c):',1)[1].split('return probes',1)[0]+'return probes\n')
(source/'Readme.md').write_text("""# Mona stereo enclosure

Each side has a single oblong grille with a straight middle. The 00 screen jig reproduces the bezel throat, pocket and carrier datums. Its four posts are test features only. The full screen plate includes part 03 and four reusable spacers.

The new shell and the six-screw covers share one layout. Print the daisy back (04), heart (08) or sunset (09). Fit only one using six M3 × 12 mm socket screws. Tap the 2.5 mm outer pilots M3 × 0.5 before installing electronics. These blind holes are 12.5 mm deep. Use only the matching 02 M3 shell. Earlier shells have a different rim or screw size.

The upper housing replaces the previous monitor, bezel, rear housing and carrier. Print one side frame first and reuse it if it fits. The full build needs two identical frames. Use the STEP files directly in CAD or edit the dimensions in build.py. PX and PY are the distances between mounting holes, not the box dimensions. The test and production posts share the same functions. Keep the reference speaker geometry in sync with measured changes to the ears. See Start here.html in the kit for assembly.

The optional rebuild uses Python 3.12, build123d 0.14.0, trimesh, numpy and shapely. Run from this Source folder. Rebuild writes new geometry to a separate Rebuild folder. Slice the resulting STL files after edits. The original 3MF files do not update automatically.

    python3 build.py ./scratch
    python3 assembly.py ./scratch verify export
    python3 connectors.py ./scratch
    python3 fit_checks.py ./scratch
    python3 panel_check.py ./scratch
    python3 pattern_check.py

The STEP assembly contains the actual printed enclosure parts plus simplified hardware references for packaging. Electronics, the flex of the leads, key mechanisms and speaker membranes are not detailed production models. Moving the camera or rotating the entire STEP does not change fit. Speaker circles face the inside of the grilles, with the flat side towards the Pi.

## Physical checks

The intended speaker centre spacing is 90 by 36 mm. This uses nominal dimensions from Waveshare and the two orthogonal views of a similar part in the build guide. It assumes a 10 mm recess from the acoustic face to the ear, a 2 mm flange, approximately 6.1 mm through holes and a 21.1 mm body. The four-post test is the first physical check. A blind pilot measures 3.4 mm nominal diameter and 12.2 mm depth. M4 threads need to be cut in the printed material. The screw head must have sufficient bearing on the ear. Use M2.5 × 8 mm screws for the compact Pi posts and M2.5 × 12 mm for the carrier. Use M3 × 12 mm for the rear cover. Keep both amplifier modules in the keyboard compartment.
""")
log='MONA BLOOM  /  CAD AND SLICE CHECKS\n\n'+(tmp/'check2.log').read_text()+(tmp/'export2.log').read_text()+(tmp/'validate2.log').read_text()+'\n'
for n in ['00','01','02','03','04','05','06','08','09']:
    r=json.loads((tmp/'qa'/n/'result.json').read_text())['sliced_plates'][0]
    log+=f"{r['objects'][0]['name']}    {r['total_predication']/60:.1f} min   {r['filaments'][0]['total_used_g']:.2f} g\n"
combo=json.loads((tmp/'qa'/'fit'/'result.json').read_text())['sliced_plates'][0]
log+=f"Combined LCD test, carrier and four spacers    {combo['total_predication']/60:.1f} min   {combo['filaments'][0]['total_used_g']:.2f} g\n"
log+='\nThree loose-part plates in cream, pink and orange. Verified toolpaths and filament assignments, no supports or slice warnings.\n'+(tmp/'plates.log').read_text()
(source/'Checks.txt').write_text(log+'\nDigital checks only. The physical mount and finished print still need testing.\n')
reuse=out/'Reuse - original case'
reuse.mkdir(exist_ok=True)
previous=out.parent/'Mona - stereo CRT'/'Reuse - original case'
for stl in previous.rglob('*.stl'):
    if stl.name.startswith(('01 Tall CRT','02 Recessed screen','03 Pink screen outline','04 Orange chin badge')):continue
    new=reuse/stl.relative_to(previous)
    new.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(stl,new)
(reuse/'Keyboard assembly.txt').write_text((previous/'Keyboard assembly.txt').read_text().replace('tall 3.5-inch CRT housing','one-piece side-firing 3.5-inch CRT housing'))
assert len(list(reuse.rglob('*.stl')))==14
class H(HTMLParser):
    def handle_starttag(self,t,attr):
        for k,url in attr:
            if k in ('src','href') and not url.startswith('https'):assert (out/url).is_file(),url
H().feed((out/'Start here.html').read_text())
zfile=out.parent/'Mona - Bloom CRT - oblong M3 kit.zip'
files=[p for p in out.rglob('*') if p.is_file() and not p.name.startswith('.') and '__pycache__' not in p.parts]
with zipfile.ZipFile(zfile,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files):z.write(p,p.relative_to(out.parent))
with zipfile.ZipFile(zfile) as z:
    assert z.testzip() is None and len(z.namelist())==len(files)
    assert not any(n.endswith(('/Rear speaker cup.stl','/Pi carrier.stl','/01 Tall CRT monitor shell.stl','/02 Recessed screen bezel.stl')) for n in z.namelist())
    print(len(files),'files, ZIP verified',zfile.stat().st_size)
