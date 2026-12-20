from pathlib import Path
from zipfile import ZipFile
import json
import xml.etree.ElementTree as E
import hashlib

folder=Path(__file__).resolve().parent
result=json.loads((folder/'result.json').read_bytes())
assert result['return_code']==0 and len(result['sliced_plates'])==1
plate=result['sliced_plates'][0]
assert not plate['warning_message'] and not plate['filament_change_times']
project=folder/'Mona pink keycaps and knob.3mf'
with ZipFile(project) as z:
    assert z.testzip() is None
    conf=json.loads(z.read('Metadata/project_settings.config'))
    assert conf['filament_colour']==['#F39BB7'] and conf['filament_type']==['PLA']
    assert conf['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle'
    assert conf['curr_bed_type']=='Textured PEI Plate',conf['curr_bed_type']
    model=E.fromstring(z.read('Metadata/model_settings.config'))
    names=[next(m.get('value') for m in o.findall('metadata') if m.get('key')=='name')
           for o in model.findall('object')]
    assert sorted(names)==sorted(['Back','Up','Undo','Talk','Left','Down','Right','Send','Knob cover'])
    core=E.fromstring(z.read('3D/3dmodel.model'))
    assert len(core.findall('.//{*}build/{*}item'))==9 and len(model.findall('plate'))==1
    gcode=z.read('Metadata/plate_1.gcode')
    markers={l for l in gcode.splitlines() if l.startswith(b'; start printing object, unique label id:')}
    assert b'#F39BB7' in gcode and len(markers)==9
    assert b'Textured PEI Plate' in gcode
    saved_md5=z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
    assert hashlib.md5(gcode).hexdigest()==saved_md5
    print(names,conf['curr_bed_type'],plate['total_predication'],plate['filaments'][0]['total_used_g'],flush=True)
