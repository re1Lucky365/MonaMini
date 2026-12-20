"""Slice the centred display kit. Only local P2S slicing, no network or printer access."""
from pathlib import Path
from zipfile import ZipFile
import sys,subprocess,hashlib,json,shutil
base=Path(__file__).resolve().parents[1]
tmp=Path(sys.argv[1]).resolve()
dest=tmp
preset=base/'checks/tall-crt/Cream monitor shell and bezel'
cli='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
for mode in sys.argv[2:]:
    q=tmp/mode
    q.mkdir(exist_ok=True)
    stl=next((dest/'Print').glob(mode+' *.stl'))
    s=json.loads((base/'bloom-rear-power/assets/process.json').read_text())
    supports=mode in ('02','04','05','07')
    color='#F5DEB8'
    settings=dict(layer_height='0.16',initial_layer_print_height='0.2',wall_loops='3',
      sparse_infill_density='16%',sparse_infill_pattern='gyroid',enable_support='1',
      outer_wall_speed=['30']*3,outer_wall_acceleration=['1200']*3,seam_position='back',
      support_critical_regions_only='0',bridge_no_support='0',support_interface_bottom_layers='3')
    settings.update(brim_type='outer_only',brim_width='2.5',brim_object_gap='0.12',
        support_on_build_plate_only='1',support_type='normal(auto)',support_style='grid',
        support_threshold_angle='40',support_top_z_distance='0.20',support_object_xy_distance='0.40',
        support_interface_top_layers='3',support_interface_spacing='0.25',support_base_pattern_spacing='2.5',
        support_interface_speed=['55']*3,initial_layer_speed=['25']*3,initial_layer_infill_speed=['60']*3,
        top_surface_speed=['30']*3,top_surface_pattern='monotonicline',top_shell_layers='6',bottom_shell_layers='5',
        ironing_type='no ironing',raft_layers='0',max_bridge_length='0')
    if not supports:
        settings.update(enable_support='0',brim_type='no_brim',layer_height='0.16' if mode=='01' else '0.1',
            wall_loops='4' if mode=='01' else '3',sparse_infill_density='15%',
            bottom_shell_layers='4',outer_wall_speed=['55' if mode=='01' else '30']*3,
            top_surface_speed=['48' if mode=='01' else '30']*3)
    if mode in ('04','07'):
        with ZipFile(next((base.parents[1]/'outputs/Mona - Current/Faster').glob('02*.3mf'))) as previous:
            fast=json.loads(previous.read('Metadata/project_settings.config'))
        keys=set(fast['different_settings_to_system'][0].split(';'))
        settings={k:fast[k] for k in keys if k in fast and k in s}
        for k in ('enable_support','brim_type','raft_layers','layer_height','support_on_build_plate_only','ironing_type','initial_layer_print_height'):
            settings[k]=fast[k]
    if mode == '07':
        # Angle the underside bridges so the new clear strips stay short.
        settings['bridge_angle']='18'
    overrides=set(settings)|set('initial_layer_print_height outer_wall_speed bridge_speed elefant_foot_compensation'.split())
    s.update(settings)
    (q/'process.json').write_text(json.dumps(s))
    cmd=[cli,'--datadir',str(q/'config'),'--load-settings',str(preset/'machine.json')+';'+str(q/'process.json'),'--load-filaments',str(preset/'filament.json'),'--filament-colour',color,'--orient','0','--arrange','1','--slice','0','--outputdir',str(q),'--export-3mf',stl.with_suffix('.3mf').name,str(stl)]
    if mode == '07':
        from vent_supports import protect
        # Export the centred project first. Blockers are local to the shell.
        prepare=cmd[:cmd.index('--slice')]+['--outputdir',str(q),'--export-3mf','shell.3mf',str(stl)]
        with (q/'prepare.log').open('w') as f:
            subprocess.run(prepare,cwd=q,stdout=f,stderr=subprocess.STDOUT,check=True)
        protect(q/'shell.3mf',q/'guarded.3mf',overrides)
        cmd=[cli,'--datadir',str(q/'config'),'--orient','0','--arrange','0',*cmd[cmd.index('--slice'):-1],str(q/'guarded.3mf')]
    with (q/'slice.log').open('w') as f:subprocess.run(cmd,cwd=q,stdout=f,stderr=subprocess.STDOUT,check=True)
    res=json.loads((q/'result.json').read_text()); assert not res['return_code']
    a=res['sliced_plates'][0]; print(mode,a['warning_message'],a['total_predication'],a['filaments'],flush=True)
    assert len(a['objects'])==1
    file=stl.with_suffix('.3mf').name
    with ZipFile(q/file) as src,ZipFile(q/'ready.3mf','w') as dst:
        for member in src.infolist():
            content=src.read(member)
            if member.filename=='Metadata/project_settings.config':
                data=json.loads(content)
                data['different_settings_to_system'][0]=';'.join(sorted(overrides&set(data)))
                content=json.dumps(data,indent=4).encode()
            dst.writestr(member,content)
    with ZipFile(q/'ready.3mf') as z:
        assert z.testzip() is None
        data=json.loads(z.read('Metadata/project_settings.config'))
        assert data['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle'
        for k in ['enable_support','brim_type','raft_layers','ironing_type','layer_height','support_on_build_plate_only']:
            assert data[k]==settings[k],(k,data[k],settings[k])
        if mode == '07':
            assert data['bridge_angle']=='18'
            assert z.read('Metadata/model_settings.config').count(b'subtype="support_blocker"')==3
        g=z.read('Metadata/plate_1.gcode')
        assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
        assert (b'; FEATURE: Support' in g)==supports
        assert (b'; FEATURE: Ironing' in g)==(mode in ('04','07'))
        print(g[:360].decode(),flush=True)
        (q/'shell.gcode').write_bytes(g)
        (q/'plate.png').write_bytes(z.read('Metadata/plate_1.png'))
        assert not a['warning_message'], a['warning_message']
    shutil.copyfile(q/'ready.3mf',dest/file)
