from pathlib import Path
import os,json,sys,zipfile,subprocess,hashlib,shutil
from xml.etree import ElementTree as ET
d=Path(os.environ['d'])
rd=Path(os.environ['rd'])
out=Path(os.environ['kit'])
preset=Path(os.environ['cad'])/'checks/tall-crt/Cream monitor shell and bezel'
cli='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
def make(key):
    is_test=key in ('test','quick')
    basename='M4 quick check' if key=='quick' else '00 M4 fit test' if is_test else 'M4 speaker frame '+key
    fname=basename+'.3mf' if is_test else 'Pair - '+basename+'.3mf'
    q=rd/'m4'/key
    q.mkdir(exist_ok=True)
    profile=json.load(open(d/'qa/04/process.json'))
    overrides=dict(initial_layer_speed=['22']*3,initial_layer_infill_speed=['32']*3,outer_wall_speed=['35']*3,inner_wall_speed=['55']*3,brim_type='no_brim',wall_loops='4',enable_arc_fitting='0',enable_support='0',resolution='0.007',elefant_foot_compensation='0.15',bridge_speed=['28']*3,sparse_infill_density='15%')
    profile.update(name='0.08mm High Quality @BBL P2S',layer_height='0.08',top_shell_layers='9',bottom_shell_layers='7',top_color_penetration_layers='9',bottom_color_penetration_layers='7',setting_id='GP205',**overrides)
    (q/'settings.json').write_text(json.dumps(profile))
    parts=[]
    for j,x in enumerate([128.] if is_test else [97.,159.]):
        path=q/(basename+str('' if is_test else ' '+str(j+1))+'.stl')
        shutil.copyfile(out/(basename+'.stl'),path)
        parts.append(dict(path=str(path),count=1,filaments=[1],assemble_index=[0],pos_x=[x],pos_y=[128],pos_z=[0],print_params={}))
    (q/'list.json').write_text(json.dumps(dict(plates=[dict(plate_name=basename,need_arrange=False,plate_params={},objects=parts)])))
    cmd=[cli,'--datadir',str(q/'config'),'--load-settings',str(preset/'machine.json')+';'+str(q/'settings.json'),'--load-filaments',str(d/'multi/pla0.json'),'--filament-colour','#F5DEB8','--orient','0','--arrange','0','--load-assemble-list',str(q/'list.json'),'--slice','0','--outputdir',str(q),'--export-3mf',fname]
    with (q/'slice.log').open('w') as f:r=subprocess.run(cmd,cwd=q,stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:print((q/'slice.log').read_text()[-670:]);sys.exit(1)
    info=json.load(open(q/'result.json'));assert info['return_code']==0 and len(info['sliced_plates'])==1
    p=info['sliced_plates'][0]
    print(fname,len(p['objects']),round(p['total_predication']/60,1),'min',round(p['filaments'][0]['total_used_g'],2),'g',p['warning_message'],flush=True)
    assert len(p['objects'])==len(parts) and not p['warning_message']
    with zipfile.ZipFile(q/fname) as z,zipfile.ZipFile(q/'persist.3mf','w') as b:
        for i in z.infolist():
            data=z.read(i.filename)
            if i.filename=='Metadata/project_settings.config':
                s=json.loads(data)
                assert s['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle' and s['layer_height']=='0.08' and s['enable_support']=='0' and s['print_settings_id']==profile['name']
                s['different_settings_to_system'][0]=';'.join(sorted(overrides.keys()))
                data=json.dumps(s,indent=4).encode()
            b.writestr(i,data)
    with zipfile.ZipFile(q/'persist.3mf') as z:
        assert z.testzip()==None
        g=z.read('Metadata/plate_1.gcode')
        assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
        assert b'; FEATURE: Support' not in g
        assert len(ET.fromstring(z.read('3D/3dmodel.model')).findall('.//{*}build/{*}item'))==len(parts)
        (q/'plate.png').write_bytes(z.read('Metadata/plate_1.png'))
        (q/'toolpath.gcode').write_bytes(g)
    shutil.copyfile(q/'persist.3mf',out/fname)
for k in sys.argv[1:]:make(k)
