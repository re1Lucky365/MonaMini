from pathlib import Path
import hashlib,zipfile,json,os,shutil,sys
from xml.etree import ElementTree as ET
q=Path(sys.argv[1])/'multi';o=Path(os.environ['dest'])
bundle=next(q.glob('*.3mf'))
results=json.loads((q/'result.json').read_text())
assert results['return_code']==0
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None
    profile=json.loads(z.read('Metadata/project_settings.config'))
    assert profile['enable_support']=='0' and profile['layer_height']=='0.16' and profile['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle'
    assert profile['filament_colour']==['#F5DEB8','#F5A5BD','#FF803C']
    assert [node.attrib['value'] for node in ET.fromstring(z.read('Metadata/model_settings.config')).findall(".//metadata[@key='extruder']")]==['1']*7+['2','3','3']
    assert len(ET.fromstring(z.read('3D/3dmodel.model')).findall('.//{*}build/{*}item'))==10
    assert len(results['sliced_plates'])==3
    for n,plate in enumerate(results['sliced_plates'],1):
        p=z.read(f'Metadata/plate_{n}.gcode')
        assert hashlib.md5(p).hexdigest()==z.read(f'Metadata/plate_{n}.gcode.md5').decode().strip().lower()
        assert b'; FEATURE: Support' not in p and not plate['warning_message']
        assert len(plate['objects'])==[7,1,2][n-1] and plate['filament_change_times']==0
        print(n, len(plate['objects']),'parts',round(plate['total_predication']/60,1),'minutes',round(plate['filaments'][0]['total_used_g'],2),'g')
        (o/'Preview'/f'Plate {n}.png').write_bytes(z.read(f'Metadata/plate_{n}.png'))
shutil.copyfile(bundle,o/bundle.name)
