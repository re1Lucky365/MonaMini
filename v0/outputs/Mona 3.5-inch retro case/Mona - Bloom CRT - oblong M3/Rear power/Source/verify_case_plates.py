from pathlib import Path
import hashlib,zipfile,json,os,shutil,sys
from xml.etree import ElementTree as ET
q=Path(os.environ['qa']);o=Path(os.environ['kit'])
upright='--upright' in sys.argv
bundle=q/('Mona - upright - 3mm holes.3mf' if upright else 'Mona - face down on raft - 3mm holes.3mf')
results=json.loads((q/'result.json').read_text())
assert results['return_code']==0
with zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None
    profile=json.loads(z.read('Metadata/project_settings.config'))
    assert profile['enable_support']=='0' and profile['layer_height']=='0.16' and profile['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle'
    assert profile['filament_colour']==['#F5DEB8']
    root=ET.fromstring(z.read('Metadata/model_settings.config'))
    objects=[{t.get('key'):t.get('value') for t in node.findall('metadata') if t.get('key')} for node in root.findall('object')]
    if upright:
        assert int(objects[0].get('raft_layers',profile['raft_layers']))==0
        assert profile['brim_type']=='outer_only' and float(profile['brim_width'])==6
        assert profile['support_on_build_plate_only']=='1' and profile['support_style']=='snug'
        assert objects[1]['brim_type']=='no_brim'
    else:
        assert objects[0]['raft_layers']=='3' and objects[0]['raft_contact_distance']=='0.24'
    assert int(objects[1].get('raft_layers',profile['raft_layers']))==0
    print(objects)
    assert [obj['extruder'] for obj in objects]==['1','1']
    assert len(ET.fromstring(z.read('3D/3dmodel.model')).findall('.//{*}build/{*}item'))==2
    assert len(results['sliced_plates'])==2
    for n,plate in enumerate(results['sliced_plates'],1):
        p=z.read(f'Metadata/plate_{n}.gcode')
        assert hashlib.md5(p).hexdigest()==z.read(f'Metadata/plate_{n}.gcode.md5').decode().strip().lower()
        support=b'; FEATURE: Support' in p
        print(n,len(plate['objects']),'parts',round(plate['total_predication']/60,1),'minutes',round(plate['filaments'][0]['total_used_g'],2),'g',support,plate['warning_message'])
        assert support==(n in (1,)) and not plate['warning_message']
        assert len(plate['objects'])==[1,1][n-1] and plate['filament_change_times']==0
        (q/f'Plate {n}.png').write_bytes(z.read(f'Metadata/plate_{n}.png'))
    assert [x.get('enable_support','0') for x in objects]==list('10')
    standalone='02 Mona - upright.3mf' if upright else '02 Mona - front on raft.3mf'
    with zipfile.ZipFile(o/'Print'/standalone) as ref:
        assert int(json.loads(ref.read('Metadata/project_settings.config'))['raft_layers'])==(0 if upright else 3)
        overrides=set(profile['different_settings_to_system'][0].split(';'))
        if upright:
            overrides.update(['brim_type','brim_width','brim_object_gap','support_top_z_distance','support_object_xy_distance','support_interface_spacing','support_interface_top_layers','support_on_build_plate_only','support_threshold_angle','support_type','support_style','top_surface_speed','top_surface_pattern','resolution'])
        else:overrides.update(['raft_contact_distance','raft_expansion','support_interface_speed','support_interface_spacing','support_interface_top_layers','support_top_z_distance','support_object_xy_distance','support_on_build_plate_only','support_type','support_style','brim_type'])
        profile['different_settings_to_system'][0]=';'.join(sorted(overrides-{''}))
    with zipfile.ZipFile(q/'checked.3mf','w') as dst:
        for item in z.infolist():
            data=z.read(item)
            dst.writestr(item,json.dumps(profile,indent=4).encode() if item.filename=='Metadata/project_settings.config' else data)
with zipfile.ZipFile(q/'checked.3mf') as result:assert result.testzip() is None
shutil.copyfile(q/'checked.3mf',o/bundle.name)
for name in ('verify_case_plates.py','case_plates.py'):shutil.copyfile(name,o/'Source'/name)
