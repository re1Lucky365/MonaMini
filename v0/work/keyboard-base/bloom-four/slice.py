"""Slice the centred display kit. Only local P2S slicing, no network or printer access."""
from pathlib import Path
from zipfile import ZipFile
import sys,subprocess,hashlib,json,shutil
base=Path(__file__).resolve().parents[1]
tmp=Path(sys.argv[1]).resolve()
dest=base.parents[1]/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four'
preset=base/'checks/tall-crt/Cream monitor shell and bezel'
cli='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
for mode in sys.argv[2:]:
    q=tmp/mode
    q.mkdir(exist_ok=True)
    stl=next((dest/'Print').glob(mode+' *.stl'))
    s=json.loads((base/'bloom-rear-power/assets/process.json').read_text())
    shell=mode=='02'
    pink=mode=='03'
    panel=pink or mode=="01"
    supports=True
    color='#F7A6BB' if pink else '#F5DEB8'
    settings=dict(layer_height='0.12' if pink else '0.16',wall_loops='4' if shell else '3',
        sparse_infill_density='14%' if shell else '16%',sparse_infill_pattern='gyroid',
        enable_support='1' if supports else '0',support_type='normal(auto)',support_style='grid' if panel else 'snug',
        brim_type='outer_and_inner' if panel else 'outer_only',
        brim_width='9' if pink else ('10' if panel else '5'),brim_object_gap='0.12',top_surface_speed=['30']*3,top_surface_pattern='monotonicline',
        outer_wall_speed=['35' if shell else '30']*3,outer_wall_acceleration=['1200']*3,
        initial_layer_print_height='0.2',initial_layer_speed=['28']*3,
        ironing_type='topmost' if shell else 'no ironing',ironing_flow='10%',ironing_spacing='0.12',ironing_speed='25',
        seam_position='back',raft_layers='0',support_on_build_plate_only='0',
        support_interface_top_layers='3',support_interface_bottom_layers='3',support_interface_spacing='0.23',
        support_threshold_angle='42',support_top_z_distance='0.20' if shell else '0.17',
        support_bottom_z_distance='0.20' if shell else '0.17',support_object_xy_distance='0.4',
        support_critical_regions_only='0',support_base_pattern_spacing='3.0',bridge_no_support='0',max_bridge_length='9')
    if pink:
        settings.update(support_threshold_angle='50',support_object_xy_distance='0.27',
                        support_base_pattern_spacing='2.2',max_bridge_length='0')
    s.update(settings)
    (q/'process.json').write_text(json.dumps(s))
    cmd=[cli,'--datadir',str(q/'config'),'--load-settings',str(preset/'machine.json')+';'+str(q/'process.json'),'--load-filaments',str(preset/'filament.json'),'--filament-colour',color,'--orient','0','--arrange','1','--slice','0','--outputdir',str(q),'--export-3mf',stl.with_suffix('.3mf').name,str(stl)]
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
                keys=set(settings)|set('initial_layer_print_height outer_wall_speed bridge_speed elefant_foot_compensation'.split())
                data['different_settings_to_system'][0]=';'.join(sorted(keys&set(data)))
                content=json.dumps(data,indent=4).encode()
            dst.writestr(member,content)
    with ZipFile(q/'ready.3mf') as z:
        assert z.testzip() is None
        data=json.loads(z.read('Metadata/project_settings.config'))
        assert data['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle'
        for k in ['enable_support','brim_type','raft_layers','ironing_type','layer_height','support_on_build_plate_only']:
            assert data[k]==settings[k],(k,data[k],settings[k])
        g=z.read('Metadata/plate_1.gcode')
        assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
        assert (b'; FEATURE: Support' in g)==supports
        assert (b'; FEATURE: Ironing' in g)==shell
        print(g[:360].decode(),flush=True)
        (q/'shell.gcode').write_bytes(g)
        (q/'plate.png').write_bytes(z.read('Metadata/plate_1.png'))
