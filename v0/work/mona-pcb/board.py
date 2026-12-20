"""Export an editable KiCad standalone board and a wiring schedule from the frozen A0 layout."""
from layout import OUT, PARTS, PADS, PROFILE
import csv, json, pathlib, uuid

route = json.loads(pathlib.Path(__file__).with_name('routes.json').read_text())
nets = [''] + sorted(set(p[2] for p in PADS) - {''})
OUT.mkdir(exist_ok=True)
def xy(x,y):
    return f'{x+100:.4f} {y+75:.4f}'
data = ['''(kicad_pcb (version 20221018) (generator mona)
 (general (thickness 1.6)) (paper "A4")
 (title_block (title "Mona controls / engineering sample") (rev "A0"))
 (layers (0 "F.Cu" signal) (31 "B.Cu" signal)
 (34 "B.Paste" user "B.Paste") (35 "F.Paste" user "F.Paste")
 (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen")
 (38 "B.Mask" user) (39 "F.Mask" user)
 (44 "Edge.Cuts" user) (48 "B.Fab" user) (49 "F.Fab" user))
 (setup (pad_to_mask_clearance 0))''']
def add(text):
    data.append(' '+text)
def stamp(label):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'mona:pcb:a0:'+label))
def silk(text,x,y,size=.8,side='F'):
    mirror='(justify mirror)' if side=='B' else ''
    add(f'(gr_text "{text}" (at {xy(x,y)}) (layer "{side}.SilkS") (effects (font (size {size} {size}) (thickness 0.14)) {mirror}))')

for i,n in enumerate(nets):add(f'(net {i} "{n}")')
for ref,(kind,x,y,L) in PARTS.items():
    add(f'(footprint "Mona:{kind}" (layer "{L}.Cu") (tstamp {stamp(ref)}) (at {xy(x,y)}) (attr through_hole)')
    for role,caption,h in [('reference',ref,0),('value',kind,1.5)]:
        add(f' (fp_text {role} "{caption}" (at 0 {h}) (layer "{L}.Fab") hide (effects (font (size 1 1) (thickness 0.15))))')
    for index,(p,n,net,u,v,od,d) in enumerate(PADS):
        if p!=ref:continue
        plating='thru_hole' if n else 'np_thru_hole'
        connection=f'(net {nets.index(net)} "{net}")' if net else ''
        add(f' (pad "{n}" {plating} circle (at {u-x:.4f} {v-y:.4f}) (size {od} {od}) (drill {d}) (layers "*.Cu" "*.Mask") {connection} (tstamp {stamp("p"+str(index))}))')
    add(')')
    if ref.startswith('SW'):
        silk(ref+' '+kind[3:].upper(),x,y+4.4)
        add(f'(gr_rect (start {xy(x-7.6,y-7.6)}) (end {xy(x+7.6,y+7.6)}) (layer "F.Fab") (width 0.1) (fill none))')
for t,x in [('J1 DIAL',8),('J2 MIC',25),('U2 LEFT',51.5),('U3 RIGHT',73.5),('J3',87.2)]:
    silk(t,x,1,.75)
for x,caption in [(3,'G'),(5.54,'3V'),(8.08,'SW'),(10.62,'DT'),(13.16,'CK'),(19,'3V'),(21.54,'G'),(24.08,'SD'),(26.62,'WS'),(29.16,'CK'),(31.7,'LR'),(86,'G'),(88.54,'5V')]:
    silk(caption,x,4.65,.70)
for x in (51.5,73.5):
    for j,t in enumerate(('LR','BK','DI','GN','SD','G','5V')):
        silk(t,x+(j-3)*2.54,4.65,.70)
silk('MONA  /  A0',12,22,1.15)
silk('1',25.35,23.61)
silk('USB  <   PICO 2   /   BOTTOM',51.5,20.5,.86)
silk('AMP POWER ONLY',83,19.8,.72)
silk('MONA  /  A0',20,21,1,'B')
silk('GND',85.3,5,.72,'B')
silk('5V',89,5,.72,'B')
for a,b in zip(PROFILE, PROFILE[1:]+PROFILE[:1]):
    add(f'(gr_line (start {xy(*a)}) (end {xy(*b)}) (layer "Edge.Cuts") (width 0.05))')
for net,layer,pts,width in route['tracks']:
    side='F' if layer==0 else 'B'
    for a,b in zip(pts,pts[1:]):
        add(f'(segment (start {xy(*a)}) (end {xy(*b)}) (width {width}) (layer "{side}.Cu") (net {nets.index(net)}) (tstamp {stamp(str(len(data)))}))')
for x,y,net in route['vias']:
    add(f'(via (at {xy(x,y)}) (size 0.65) (drill 0.3) (layers "F.Cu" "B.Cu") (net {nets.index(net)}) (tstamp {stamp(str(len(data)))}))')
for side in ('F','B'):
    add(f'''(zone (net {nets.index("GND")}) (net_name "GND") (layer "{side}.Cu") (tstamp {stamp(side)})
     (hatch edge 0.5) (connect_pads yes (clearance 0.25))
     (min_thickness 0.25) (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4))
     (polygon (pts (xy 100.5 75.5) (xy 191.5 75.5) (xy 191.5 109.25) (xy 185 109.25) (xy 185 117.5) (xy 100.5 117.5))))''')
(OUT/'Mona A0.kicad_pcb').write_text('\n'.join(data)+'\n)\n')
with (OUT/'Pin map.csv').open('w',newline='') as output:
    tab=csv.writer(output)
    tab.writerow(('Ref','Part','Pin','Signal','X mm from left','Y mm from rear','Drill mm','Side'))
    for ref,n,net,x,y,od,d in PADS:
        if n:tab.writerow((ref,PARTS[ref][0],n,net or 'NC',x,y,d,PARTS[ref][3]))
