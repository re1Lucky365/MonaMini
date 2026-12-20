"""Create editable, pre-oriented Bambu Studio projects for a P2S with a 0.4 mm nozzle."""
from pathlib import Path
import json
import subprocess
import sys
from zipfile import ZipFile

here = Path(__file__).resolve().parent
qa = here.parent/'checks/left-knob-inset-floor'
out = here.parents[2]/'outputs/Mona 3.5-inch retro case/Left knob - inset screw-on floor'
profiles = Path('/Applications/BambuStudio.app/Contents/Resources/profiles/BBL')
cli = '/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'

def settings(path):
    conf = json.loads(path.read_text())
    if 'inherits' in conf:
        parent = conf.pop('inherits')
        return settings(next(profiles.rglob(parent+'.json'))) | conf
    return conf

def plate(name, paths, colour, support):
    staging = qa/name
    staging.mkdir(exist_ok=True)
    machine = settings(profiles/'machine/Bambu Lab P2S 0.4 nozzle.json')
    process = settings(profiles/'process/0.16mm High Quality @BBL P2S.json')
    process.update(enable_support=str(int(support)),support_type='normal(auto)',
                   support_on_build_plate_only='1',support_top_z_distance='0.20',
                   wall_loops='3',sparse_infill_density='15%',seam_position='back',
                   brim_type='outer_only' if support else 'no_brim',brim_width='4',
                   brim_object_gap='0.12',ironing_type='no ironing',outer_wall_speed='65',
                   curr_bed_type='Textured PEI Plate',elefant_foot_compensation='0.15')
    filament = settings(profiles/'filament/Bambu PLA Basic @BBL P2S.json')
    filament.update(filament_colour=[colour], default_filament_colour=[colour])
    for k,v in [('machine',machine),('process',process),('filament',filament)]:
        (staging/(k+'.json')).write_text(json.dumps(v))
    command = [cli,'--datadir',str(staging/'profiles'),'--load-settings',
               str(staging/'machine.json')+';'+str(staging/'process.json'),
               '--load-filaments',str(staging/'filament.json'),'--orient','0',
               '--arrange','1','--ensure-on-bed','--slice','0','--outputdir',str(staging),
               '--export-3mf', name+'.3mf']
    with (staging/'slice.log').open('w') as log:
        subprocess.run(command+[str(path) for path in paths],
                       cwd=staging,stdout=log,stderr=subprocess.STDOUT,check=True)
    result = json.loads((staging/'result.json').read_text())
    assert result['return_code']==0 and len(result['sliced_plates'])==1, result
    f = staging/(name+'.3mf')
    with ZipFile(f) as archive:
        assert archive.testzip() is None
        assert any(n.endswith('.model') for n in archive.namelist())
    plate_info = result['sliced_plates'][0]
    assert not plate_info.get('warning_message'), plate_info
    assert len(plate_info['objects']) == len(paths)
    print(name, 'objects:', len(paths), 'minutes:', round(plate_info['total_predication']/60), flush=True)
    (out/f.name).write_bytes(f.read_bytes())

if __name__ == '__main__':
    parts = sorted(out.glob('0? *.stl'))
    assert len(parts) == 3
    if sys.argv[1]=='shell':
        plate('Full housing - inset screw-on floor', parts[:2], '#F1DFC6', True)
    elif sys.argv[1]=='fit':
        plate('One corner - screw fit', sorted((qa/'fit_parts').glob('*.stl')), '#F1DFC6', True)
    else:
        plate('Pink spring-grip knob', parts[2:], '#F39BB7', False)
