"""Slice each part separately to keep the inexpensive check first."""
import json,os,sys,subprocess,shutil,hashlib
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
base=Path(__file__).resolve().parents[1]
out=base.parents[1]/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Right-side USB-C power'
tmp=Path(sys.argv[1])
preset=base/'checks/tall-crt/Cream monitor shell and bezel'
cli='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
for n in sys.argv[2:]:
    assert n in ('00','02')
    stl=next((out/'Print').glob(n+' *.stl'))
    plate=stl.with_suffix('.3mf')
    inputs=[stl]
    q=tmp/'qa'/n;q.mkdir(exist_ok=True)
    data=json.loads((preset/'process.json').read_text())
    sup='1'
    data.update(enable_support=sup,support_type='normal(auto)',support_style='snug',support_on_build_plate_only='1',support_object_xy_distance='0.4',support_top_z_distance='0.2',brim_type='no_brim',wall_loops='4',sparse_infill_density='15%',outer_wall_speed=['55']*3,bridge_speed=['28']*3,elefant_foot_compensation='0.17')
    (q/'process.json').write_text(json.dumps(data))
    cmd=[cli,'--datadir',str(q/'config'),'--load-settings',str(preset/'machine.json')+';'+str(q/'process.json'),'--load-filaments',str(preset/'filament.json'),'--filament-colour','#F5DEB8','--orient','0','--arrange','1','--slice','0','--outputdir',str(q),'--export-3mf',plate.name,*map(str,inputs)]
    with (q/'slice.log').open('w') as log:subprocess.run(cmd,cwd=q,stdout=log,stderr=subprocess.STDOUT,check=True)
    r=json.loads((q/'result.json').read_text())
    assert not r['return_code']
    p=r['sliced_plates'][0]
    print(plate.name,round(p['total_predication']/60,1),'minutes',round(p['filaments'][0]['total_used_g'],2),'g',p['warning_message'],flush=True)
    assert len(p['objects'])==len(inputs) and not p['warning_message']
    with ZipFile(q/plate.name) as z:
        assert z.testzip() is None
        cfg=json.loads(z.read('Metadata/project_settings.config'))
        assert cfg['enable_support']==sup and cfg['wall_loops']=='4' and cfg['layer_height']=='0.16' and cfg['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle'
        g=z.read('Metadata/plate_1.gcode')
        assert (b'; FEATURE: Support' in g)==(sup=='1') and hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
        (q/'plate.png').write_bytes(z.read('Metadata/plate_1.png'))
    with ZipFile(q/plate.name) as source,ZipFile(q/'settings.3mf','w') as result:
        for member in source.infolist():
            content=source.read(member)
            if member.filename=='Metadata/project_settings.config':
                config=json.loads(content)
                overrides=set('enable_support support_type support_style support_on_build_plate_only support_object_xy_distance support_top_z_distance brim_type wall_loops sparse_infill_density outer_wall_speed bridge_speed elefant_foot_compensation'.split())
                config['different_settings_to_system'][0]=';'.join(sorted(overrides))
                content=json.dumps(config,indent=4).encode()
            result.writestr(member,content)
    shutil.copyfile(q/'settings.3mf',plate)
    with ZipFile(plate) as z:
        assert z.testzip()==None and z.read('Metadata/plate_1.gcode')==g

