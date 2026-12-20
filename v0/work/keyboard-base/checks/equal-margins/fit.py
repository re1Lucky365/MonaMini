from pathlib import Path
import sys, numpy as np
from build123d import Rot, Pos, export_stl
import trimesh
root=Path.cwd()
tmp=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'work/keyboard-base'))
import module_dial as dial
import encoder
old=Path('/tmp/mona-key-layout/check.py').read_text()
old=old.split('for upper in upper_parts:')[0]
# Original validation uses __file__ to identify its temporary generation directory.
old=old.replace('tmp=Path(__file__).resolve().parent', 'tmp=Path("/tmp/mona-dial.AXWB32")')
from build123d import export_brep,import_brep
cache=Path('/tmp/mona-dial.AXWB32/cad-cache')
if (cache/'done').exists():
    import importlib.util
    src=root/'work/mona-case/amp-revision/model.py'
    spec=importlib.util.spec_from_file_location("case",src)
    case=importlib.util.module_from_spec(spec)
    sys.argv=[str(src),str(tmp/'checks')]
    spec.loader.exec_module(case)
    keys=[(case.MID+c*22-(11 if y==17 else 15),y) for y in [17,36.05] for c in [-1.5,-.5,.5,1.5]]
    shell,floor,board,*upper_parts=[import_brep(cache/(str(i)+'.brep')) for i in range(7)]
    shell=import_brep(tmp/'shell.brep')
    at=case.DECK*Pos(39.20000076293945,26.525,0)
    caps=[case.DECK*case.box(x-9.25,x+9.25,y-9.25,y+9.25,.25,18.) for x,y in keys]
    def clear(label,a,b):
        vol=sum(s.volume for s in a.intersect(b))
        assert vol<.015,(label,vol)
else:
    exec(compile(old,'case_properties','exec'))
    cache.mkdir(exist_ok=True)
    for i,v in enumerate([shell,floor,board]+upper_parts):export_brep(v,cache/(str(i)+'.brep'))
    (cache/'done').touch()
from build123d import Pos,Rot
plate=dial.insert()
knob=dial.knob()
shaft=at*Pos(dial.SHAFT_OFFSET_X,0,0)
mounted_plate=at*Pos(0,0,-2.1)*plate
clear('insert seats in existing keyboard',mounted_plate,shell)
# Datums relative to shaft and deck surface. Header and plug point rearward.
# PCB incl small solder tips, can, plastic header, female jumper & bend.
parts={
 'metal housing': case.box(-6.2,6.2,-6.2,6.2,-9,-2.105),
 'circuit board and solder tips': case.box(-8.9,11.15,-11.1,16.9,-13,-9),
 'header block':case.box(-7.3,7.3,12.5,17.8,-9,-6.3),
 'female jumper housing':case.box(-7.3,7.3,17.8,30.5,-10.5,-6.3),
 'rearward wiring bending toward floor':case.side_prism(-6,6,[(30.45,-8.1),(31.1,-8.4),(32,-10.1),(34,-14),(35,-14.6),(38,-15.1),(38,-17.4),(35,-17.0),(33,-16.3),(31.2,-12.1),(30.45,-10.3)]),
}
below_keys=[case.DECK*case.box(x-7.3,x+7.3,y-7.3,y+7.3,-13.6,-5.6) for x,y in keys]
for label,part in parts.items():
    loc=shaft*Pos(0,0,-dial.COLLAR_DROP)*part
    for obsname,ob in [('shell',shell),('floor',floor),('Pico',board),('insert',mounted_plate)]+[('monitor',a) for a in upper_parts]+[('switch solder leads',a) for a in below_keys]:
        clear(label+' against '+obsname,loc,ob)
for z in (.75,1.65):
    loc=shaft*Pos(0,0,z)*knob
    nut=shaft*case.cylinder(0,0,-.75,2.35,6.25)
    bushing=shaft*case.cylinder(0,0,-4.3,2.7,3.5)
    tip=shaft*case.cylinder(0,0,2.7,15.75 if z>1 else 14.85,3.0)
    for ob in [shell,mounted_plate,nut,bushing,tip]+caps+upper_parts:
        clear('knob in released and pressed position',loc,ob)
clear('revised shell and floor',shell,floor)
clear('revised shell and Pico',shell,board)
for part in upper_parts:
    clear('monitor and revised shell',part,shell)
for cap,(x,y) in zip(caps,keys,strict=True):
    clear('key travel and revised shell',cap,shell)
    clear('switch body',case.DECK*case.box(x-7.045,x+7.045,y-7.045,y+7.045,-5.6,1),shell)
print('Case, eight switches, moving caps, both knob positions, PCB, header and wire bend clear.',flush=True)
