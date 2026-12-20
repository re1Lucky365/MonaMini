"""Export independent, already-sliced P2S plates. Never contacts a printer."""
from pathlib import Path
from zipfile import ZipFile
import sys,subprocess,hashlib,json,shutil
base=Path(__file__).resolve().parents[1]
tmp=Path(sys.argv[1]).resolve()
dest=base.parents[1]/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt'
preset=base/'checks/tall-crt/Cream monitor shell and bezel'
cli='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
for mode in sys.argv[2:]:
    q=tmp/mode
    q.mkdir(exist_ok=True)
    stl=next((dest/'Print').glob(mode+' *.stl'))
    s=json.loads((tmp/'qa/02/process.json').read_text())
    shell=mode=='02'
    settings=dict(layer_height='0.16',wall_loops='4',sparse_infill_density='15%',sparse_infill_pattern='gyroid',
        enable_support='1' if shell else '0',support_type='normal(auto)',support_style='snug',
        brim_type='no_brim',top_surface_speed=['48']*3,top_surface_pattern='monotonicline',
        raft_layers='3' if shell else '0',raft_contact_distance='0.2',raft_expansion='3',
        support_on_build_plate_only='1',support_interface_top_layers='3',support_interface_spacing='0.25',
        support_threshold_angle='48',support_top_z_distance='0.20',support_object_xy_distance='0.4',
        support_critical_regions_only='0',support_base_pattern_spacing='2.5',bridge_no_support='0',max_bridge_length='0')
    s.update(settings)
    (q/'process.json').write_text(json.dumps(s))
    cmd=[cli,'--datadir',str(q/'config'),'--load-settings',str(preset/'machine.json')+';'+str(q/'process.json'),'--load-filaments',str(preset/'filament.json'),'--filament-colour','#F5DEB8','--orient','0','--arrange','1','--slice','0','--outputdir',str(q),'--export-3mf',stl.with_suffix('.3mf').name,str(stl)]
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
        assert data['printer_settings_id']=='Bambu Lab P2S 0.4 nozzle' and data['support_on_build_plate_only']=='1'
        assert data['enable_support']==settings['enable_support'] and data['raft_layers']==settings['raft_layers']
        g=z.read('Metadata/plate_1.gcode')
        assert hashlib.md5(g).hexdigest()==z.read('Metadata/plate_1.gcode.md5').decode().strip().lower()
        assert (b'; FEATURE: Support' in g)==shell
        (q/'shell.gcode').write_bytes(g)
        (q/'plate.png').write_bytes(z.read('Metadata/plate_1.png'))
    shutil.copyfile(q/'ready.3mf',dest/file)
