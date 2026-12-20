from pathlib import Path
import hashlib,zipfile,json,os,shutil,sys
from xml.etree import ElementTree as ET
q=Path(os.environ['qa']);o=Path(os.environ['kit'])
bundle=next(q.glob('Mona*.3mf'))
results=json.loads((q/'result.json').read_text())
assert results['return_code']==0
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None
    profile=json.loads(z.read('Metadata/project_settings.config'))
    assert profile['enable_support']=='0' and profile['layer_height']=='0.16' and profile['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle'
    assert profile['filament_colour']==['#F5DEB8','#F5A5BD','#FF803C']
    root=ET.fromstring(z.read('Metadata/model_settings.config'))
    objects=[{t.get('key'):t.get('value') for t in node.findall('metadata') if t.get('key')} for node in root.findall('object')]
    print(objects)
    assert [obj['extruder'] for obj in objects]==['1','1','2','3','3','1']
    assert len(ET.fromstring(z.read('3D/3dmodel.model')).findall('.//{*}build/{*}item'))==6
    assert len(results['sliced_plates'])==5
    for n,plate in enumerate(results['sliced_plates'],1):
        p=z.read(f'Metadata/plate_{n}.gcode')
        assert hashlib.md5(p).hexdigest()==z.read(f'Metadata/plate_{n}.gcode.md5').decode().strip().lower()
        support=b'; FEATURE: Support' in p
        print(n,len(plate['objects']),'parts',round(plate['total_predication']/60,1),'minutes',round(plate['filaments'][0]['total_used_g'],2),'g',support,plate['warning_message'])
        assert support==(n in (1,5)) and not plate['warning_message']
        assert len(plate['objects'])==[1,1,1,2,1][n-1] and plate['filament_change_times']==0
        (q/f'Plate {n}.png').write_bytes(z.read(f'Metadata/plate_{n}.png'))
    assert [x.get('enable_support','0') for x in objects]==list('100001')
    with zipfile.ZipFile(next((Path(os.environ['oldkit'])/'Print').glob('02*.3mf'))) as ref:
        profile['different_settings_to_system'][0]=json.loads(ref.read('Metadata/project_settings.config'))['different_settings_to_system'][0]
    with zipfile.ZipFile(q/'checked.3mf','w') as dst:
        for item in z.infolist():
            data=z.read(item)
            dst.writestr(item,json.dumps(profile,indent=4).encode() if item.filename=='Metadata/project_settings.config' else data)
with zipfile.ZipFile(q/'checked.3mf') as result:assert result.testzip() is None
shutil.copyfile(q/'checked.3mf',o/bundle.name)
for name in ('verify_case_plates.py','case_plates.py'):shutil.copyfile(name,o/'Source'/name)
