"""Compare rotations of the identical, verified prewired shell. Angles from face up."""
import numpy as np, trimesh, os,sys,subprocess,json,hashlib,shutil
from pathlib import Path
from zipfile import ZipFile
tmp=Path(sys.argv[1]); out=Path(os.environ['kit']); base=Path(__file__).resolve().parents[1]
preset=base/'checks/tall-crt/Cream monitor shell and bezel'
cli='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
ori=trimesh.load_mesh(next((out/'Print').glob('02*.stl')))
for arg in sys.argv[2:]:
    angle=float(arg.split('_')[0])
    label={0:'Rear rim down',45:'Diagonal',90:'Upright',180:'Front down on raft'}.get(angle,'Tilt')
    m=ori.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(np.deg2rad(angle-180),[1,0,0]))
    if angle==90:m.apply_transform(trimesh.transformations.rotation_matrix(np.deg2rad(90),[0,0,1]))
    m.apply_translation([-m.bounds[:,0].mean(),-m.bounds[:,1].mean(),-m.bounds[0,2]])
    q=tmp/'finish'/arg;q.mkdir(parents=True,exist_ok=True)
    stl=q/('Mona - bottom exit - '+label+'.stl')
    if os.environ.get('MONA_SAMPLE')=='1':stl=q/'Screw and surface check.stl'
    plate=stl.with_suffix('.3mf')
    m.export(stl)
    assert m.is_volume and abs(m.volume-ori.volume)<.1
    x=trimesh.load_mesh(stl);assert x.is_volume and abs(x.volume-ori.volume)<.5
    face=ori.triangles[:, :, 2].max(axis=1)<.001
    print('Design',arg,'front starts at',round(float(m.triangles[face,:,2].min()),2),'volume',round(m.volume,2),flush=True)
    data=json.loads((tmp/'qa/02/process.json').read_text())
    overrides=dict(brim_type='outer_only',brim_width='9' if angle==45 else '6',brim_object_gap='0.12',
        top_surface_speed=['48']*3,top_surface_pattern='monotonicline',
        support_on_build_plate_only='1',support_interface_top_layers='3',support_interface_spacing='0.4',
        support_threshold_angle='32',support_top_z_distance='0.2',support_object_xy_distance='0.4')
    if '_tree' in arg:overrides.update(support_type='tree(auto)',support_style='tree_organic')
    if angle==180:
        overrides.update(raft_layers='3',raft_contact_distance='0.24',raft_expansion='3',
            brim_type='no_brim',support_top_z_distance='0.24',support_interface_spacing='0.25',
            support_interface_speed=['48']*3, support_interface_top_layers='3',
            support_object_xy_distance='0.45',support_on_build_plate_only='1',
            support_type='normal(auto)', support_style='snug')
    data.update(overrides)
    (q/'process.json').write_text(json.dumps(data))
    cmd=[cli,'--datadir',str(q/'config'),'--load-settings',str(preset/'machine.json')+';'+str(q/'process.json'),'--load-filaments',str(preset/'filament.json'),'--filament-colour','#F5DEB8','--orient','0','--arrange','1','--slice','0','--outputdir',str(q),'--export-3mf',plate.name,str(stl)]
    with (q/'slice.log').open('w') as log:subprocess.run(cmd,cwd=q,stdout=log,stderr=subprocess.STDOUT,check=True)
    result=json.loads((q/'result.json').read_text())
    assert not result['return_code']
    p=result['sliced_plates'][0]
    print(arg,plate.name,round(p['total_predication']/60,1),'minutes',round(p['filaments'][0]['total_used_g'],2),'g',p['warning_message'],flush=True)
    assert len(p['objects'])==1
    with ZipFile(plate) as z:
        assert z.testzip() is None
        cfg=json.loads(z.read('Metadata/project_settings.config'))
        assert cfg['enable_support']=='1' and cfg['wall_loops']=='4' and cfg['layer_height']=='0.16' and cfg['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle'
        assert cfg['brim_type']==overrides['brim_type'] and cfg['top_surface_speed'][0]=='48'
        if angle==180:
            assert int(cfg['raft_layers'])==3 and abs(float(cfg['raft_contact_distance'])-.24)<.001
        g=z.read('Metadata/plate_1.gcode')
        assert b'; FEATURE: Support' in g and hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
        (q/'plate.png').write_bytes(z.read('Metadata/plate_1.png'))
        (q/'job.gcode').write_bytes(g)
    with ZipFile(plate) as source,ZipFile(q/'checked.3mf','w') as dst:
        for member in source.infolist():
            content=source.read(member)
            if member.filename=='Metadata/project_settings.config':
                config=json.loads(content)
                keys=set('enable_support support_type support_style support_on_build_plate_only support_object_xy_distance support_top_z_distance brim_type wall_loops sparse_infill_density outer_wall_speed bridge_speed elefant_foot_compensation'.split())
                config['different_settings_to_system'][0]=';'.join(sorted(keys|set(overrides)))
                content=json.dumps(config,indent=4).encode()
            dst.writestr(member,content)
    with ZipFile(q/'checked.3mf') as z:assert z.testzip()==None and z.read('Metadata/plate_1.gcode')==g
