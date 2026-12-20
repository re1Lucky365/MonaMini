"""Collision and service checks for the concealed encoder hardware."""
import importlib.util
import json
import sys
from pathlib import Path
from build123d import Pos, import_brep
root = Path.cwd()
out = Path(__file__).resolve().parent
cache = Path(sys.argv[1])
sys.path.insert(0,str(root/'work/keyboard-base'))
import encoder_mount as mount
import ky040_knob as dial

src = root/'work/mona-case/amp-revision/model.py'
spec = importlib.util.spec_from_file_location('mona_case',src)
case = importlib.util.module_from_spec(spec)
sys.argv = [str(src),str(out)]
spec.loader.exec_module(case)
shell = import_brep(out/'shell.brep')
floor, pico, *monitor = [import_brep(cache/f'{i}.brep') for i in range(1,7)]
dimensions = json.loads((out/'layout.json').read_text())
shaft = case.DECK * Pos(dimensions['shaft_x'],dimensions['shaft_y'],0)
keys = [(case.MID + col*case.PITCH_X + shift, y) for y,shift in [(17,-11),(36.05,-15)]
        for col in [-1.5,-.5,.5,1.5]]
count = 0
def clear(label, a, b):
    global count
    volume = sum(s.volume for s in a.intersect(b))
    assert volume < .005, (label,volume)
    count += 1

# Larger than the nominal PCB. Solder-tip allowance is checked separately since
# the washers bear on the board. No solder belongs inside the screw holes.
pcb = case.box(-8.9,11.15,-11.1,16.9,-12.8,-11.2)
solder = case.box(-8.9,11.15,-11.1,16.9,-15.2,-12.8)
for x,y in mount.HOLES:
    pcb -= mount.cylinder(x,y,-13,-11,1.5)
    solder -= mount.cylinder(x,y,-15.3,-12.7,2.65)
barrel = mount.cylinder(0,0,-4.305,2.7,3.5)
parts = {
    'PCB':pcb, 'solder-tip envelope':solder, 'barrel':barrel,
    'encoder can':case.box(-6.2,6.2,-6.2,6.2,-11.2,-4.305),
    'shaft':mount.cylinder(0,0,2.7,15.75,3.0),
    'header':case.box(-7.3,7.3,12.5,17.8,-11.2,-8.5),
}
plug = case.box(-7.3,7.3,17.8,30.5,-12.7,-8.5)
bend = Pos(0,0,-2.2) * case.side_prism(-6,6,[(30.45,-8.1),(31.1,-8.4),
    (32,-10.1),(34,-14),(35,-14.6),(38,-15.1),(38,-17.4),(35,-17.0),
    (33,-16.3),(31.2,-12.1),(30.45,-10.3)])
obstacles = [('shell',shell),('Pico',pico)] + [('monitor',part) for part in monitor]
for x,y in keys:
    obstacles.append(('switch leads',case.DECK*case.box(x-7.3,x+7.3,y-7.3,y+7.3,-13.6,-5.6)))
for name,part in {**parts,'jumper plug':plug,'wire bend':bend}.items():
    for obstacle,solid in [*obstacles,('floor',floor)]:
        clear(name+' vs '+obstacle,shaft*part,solid)

# Continuous swept envelopes along the insertion axis. As the floor is removed,
# the cartridge can rise until the PCB rests against the ends of both posts.
sweeps = {
    'board':case.box(-8.9,11.15,-11.1,16.9,-55,-11.2),
    'can':case.box(-6.2,6.2,-6.2,6.2,-55,-4.305),
    'barrel':mount.cylinder(0,0,-55,2.7,3.5),
    'shaft':mount.cylinder(0,0,-55,15.75,3.),
    'header':case.box(-7.3,7.3,12.5,17.8,-55,-8.5),
}
for name,part in sweeps.items():
    for obstacle,solid in obstacles:
        clear('loading '+name+' vs '+obstacle,shaft*part,solid)

# M2 x 6, 0.4 washer and 1.6 board leave 4.0 mm thread engagement.
# The smooth clearance and the screw core are checked in their own zones.
for x,y in mount.HOLES:
    washer = mount.cylinder(x,y,-13.2,-12.8,2.5)-mount.cylinder(x,y,-13.3,-12.7,1.1)
    head = mount.cylinder(x,y,-14.8,-13.2,2.05)
    shank = mount.cylinder(x,y,-13.2,-11.2,1.)
    core = mount.cylinder(x,y,-11.2,-7.2,.80)
    line = mount.cylinder(x,y,-55,-14.8,2.5)
    for name,part in [('washer',washer),('head',head),('screw',shank),('core',core),('driver',line)]:
        for obstacle,solid in obstacles:
            clear(name+' access vs '+obstacle,shaft*part,solid)
        for component,solid in {**parts,'plug':plug,'bend':bend}.items():
            clear(name+' vs '+component,part,solid)
        if name != 'driver':
            clear(name+' vs floor',shaft*part,floor)
    assert -7.2 < mount.PILOT_END
knob = dial.knob()
caps = [case.DECK*case.box(x-9.25,x+9.25,y-9.25,y+9.25,.25,18.) for x,y in keys]
nut = shaft*(mount.cylinder(0,0,-.75,2.35,6.25)-mount.cylinder(0,0,-1,3,3.55))
clear('nut vs shell',nut,shell)
for position,tip in ((.75,14.85),(1.65,15.75)):
    installed = shaft*Pos(0,0,position)*knob
    for solid in [shell,nut,shaft*barrel,shaft*mount.cylinder(0,0,2.7,tip,3.0),*caps,*monitor]:
        clear('knob travel',installed,solid)
for (x,y),cap in zip(keys,caps,strict=True):
    clear('keycap travel',cap,shell)
    clear('switch opening',case.DECK*case.box(x-7.045,x+7.045,y-7.045,y+7.045,-5.6,1),shell)
for other in [floor,pico,*monitor]:
    clear('assembled enclosure',shell,other)
print(f'{count} interference checks passed, including continuous module insertion and a 5 mm driver path to each head with the floor removed.')
