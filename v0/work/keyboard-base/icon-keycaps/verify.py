"""Check the sliced plate, including extrusion positions inside the eight MX bores."""
import re,sys,hashlib,math,json
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
work=Path(sys.argv[1])
folder=work/'finished'
result=json.loads((folder/'result.json').read_text())
assert result['return_code']==0 and len(result['sliced_plates'])==1
plate=result['sliced_plates'][0]
assert not plate['warning_message'] and not plate['filament_change_times']
project=folder/'Mona pink icon keycaps.3mf'
with ZipFile(project) as z:
    assert z.testzip() is None
    conf=json.loads(z.read('Metadata/project_settings.config'))
    for k,val in {'printer_settings_id':'Bambu Lab P2S 0.4 nozzle','filament_colour':['#F39BB7'],
                  'filament_type':['PLA'],'layer_height':'0.12','curr_bed_type':'Textured PEI Plate',
                  'enable_support':'1','support_type':'normal(manual)','top_surface_pattern':'monotonicline'}.items():
        assert conf[k]==val,(k,conf[k])
    g=z.read('Metadata/plate_1.gcode')
    assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
    ids={l for l in g.splitlines() if l.startswith(b'; start printing object, unique label id:')}; assert len(ids)==8
    cfg=E.fromstring(z.read('Metadata/model_settings.config'))
    objs=cfg.findall('object'); assert len(objs)==8
    labels={o.find("metadata[@key='name']").get('value') for o in objs}
    assert labels==set('Back Up Undo Talk Left Down Right Send'.split())
    for o in objs:
        assert sorted(p.get('subtype') for p in o.findall('part'))==['normal_part','support_enforcer','support_enforcer']
    core=E.fromstring(z.read('3D/3dmodel.model')); centers=[]
    for item in core.findall('.//{*}build/{*}item'):
        m=[float(x) for x in item.get('transform').split()]
        assert m[:9]==[1,0,0,0,1,0,0,0,1] and abs(m[11]-4.685)<.01
        centers.append(tuple(m[9:11]))
    assert len(centers)==8

feature=''; height=x=y=0; supported=set(); faces=set()
for line in g.decode().splitlines():
    if line.startswith('; Z_HEIGHT:'): height=float(line.split()[-1])
    if line.startswith('; FEATURE:'): feature=line.partition(': ')[2].strip()
    if not line.startswith(('G0 ','G1 ','G2 ','G3 ')):continue
    v={k:float(value) for k,value in re.findall(r'([XYEIJ])(-?\d*\.?\d+)',line)}
    xx,yy=v.get('X',x),v.get('Y',y)
    if v.get('E',0)>0 and ('X' in v or 'Y' in v):
        if feature.startswith('Top surface') and height>9.24:
            faces.update(c for c in centers if max(abs(xx-c[0]),abs(yy-c[1]))<8)
        if feature.startswith('Support'):
            if 'I' in v or 'J' in v:
                cx,cy=x+v.get('I',0),y+v.get('J',0)
                radius=math.hypot(x-cx,y-cy)
                a=math.atan2(y-cy,x-cx); b=math.atan2(yy-cy,xx-cx)
                sweep=(b-a)%(2*math.pi) if line.startswith('G3') else -((a-b)%(2*math.pi))
                n=max(1,math.ceil(abs(sweep)*radius/.25))
                points=[(cx+radius*math.cos(a+sweep*i/n),cy+radius*math.sin(a+sweep*i/n)) for i in range(n+1)]
            else:
                n=max(1,math.ceil(math.hypot(xx-x,yy-y)/.25))
                points=[(x+(xx-x)*i/n,y+(yy-y)*i/n) for i in range(n+1)]
            for px,py in points:
                c=min(centers,key=lambda c:(px-c[0])**2+(py-c[1])**2)
                dx,dy=abs(px-c[0]),abs(py-c[1])
                if height<1.77 and math.hypot(dx,dy)<3: supported.add(c)
                if 1.80<height<5.94:
                    assert not (max(dx,dy)<2.18 and min(dx,dy)<.76),(height,c,dx,dy)
    x,y=xx,yy
assert len(supported)==8 and len(faces)==8,(supported,faces)
print(f"Eight clear sockets, supported sleeves and face-up top layers. {plate['total_predication']/60:.1f} minutes, {plate['filaments'][0]['total_used_g']:.2f} g.")
