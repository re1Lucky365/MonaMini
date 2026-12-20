import json
import subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[3]
checks=Path(__file__).resolve().parent
checks=checks/'landscape'
out=root/'outputs/Mona 3.5-inch retro case'
models=sorted(out.rglob('*.stl'))
profiles=Path('/Applications/BambuStudio.app/Contents/Resources/profiles/BBL')
# Resolve inheritance explicitly so the CLI can also run with a clean user profile.
def flattened(path):
    d=json.loads(path.read_text())
    base={}
    if 'inherits' in d:
        base=flattened(next(profiles.rglob(d['inherits']+'.json')))
    base.update(d)
    base.pop('inherits',None)
    return base
categories=[('machine','Bambu Lab P2S 0.4 nozzle'),('process','0.20mm Standard @BBL P2S'),('filament','Bambu PLA Basic @BBL P2S')]
for cat,name in categories:
    conf=flattened(profiles/cat/(name+'.json'))
    if cat=='process':
        conf.update(enable_support='1', support_type='normal(auto)', support_on_build_plate_only='1',
                    wall_loops='3',sparse_infill_density='15%')
    (checks/(cat+'.json')).write_text(json.dumps(conf))
command=['/Applications/BambuStudio.app/Contents/MacOS/BambuStudio','--datadir',str(checks/'profiles'),
         '--load-settings',str(checks/'machine.json')+';'+str(checks/'process.json'),
         '--load-filaments',str(checks/'filament.json'),'--orient','0','--arrange','1','--ensure-on-bed',
         '--slice','0','--outputdir',str(checks),'--export-3mf','keyboard-check.3mf']+[str(m) for m in models]
result=subprocess.run(command)
raise SystemExit(result.returncode)
