"""Mona case-only P2S project, using the original saved orientation of each part."""
from pathlib import Path
import json,os,subprocess,sys,shutil
q=Path(os.environ['qa']);o=Path(os.environ['dest']);c=Path(os.environ['cad']); kit=Path(os.environ['kit']);scratch=Path(os.environ['scratch'])
preset=c/'checks/tall-crt/Cream monitor shell and bezel'
cli='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
def part(n): return next((o/'Print').glob(n+' *.stl'))
def power(n):return next((kit/'Print').glob(n+' *.stl'))
lat=o/'Reuse - original case/Keyboard/Orange sliding latch.stl'
plates=[
 ('Cream - open wire slot shell',1,[(power('02'),128,128)],True),
 ('Cream - daisy back M3',1,[(part('04'),128,128)],False),
 ('Pink - screen bezel',2,[(part('05'),128,128)],False),
 ('Orange - flower and latch',3,[(part('06'),128,148),(lat,128,120)],False),
 ('Optional - USB-C fit test',1,[(power('00'),128,128)],True)]
assembly=[]
for name,color,items,support in plates:
 objs=[]
 for path,x,y in items:
    local=q/path.name
    shutil.copyfile(path,local)
    objs.append(dict(path=str(local),count=1,filaments=[color],assemble_index=[0],pos_x=[x],pos_y=[y],pos_z=[0],print_params={'enable_support':'1'} if support else {}))
 assembly.append(dict(plate_name=name,need_arrange=False,plate_params={},objects=objs))
(q/'list.json').write_text(json.dumps(dict(plates=assembly)))
colors=['#F5DEB8','#F5A5BD','#FF803C']
filaments=[]
for idx,col in enumerate(colors):
 s=json.loads((preset/'filament.json').read_text());s['filament_colour']=[col];fn=q/('pla'+str(idx)+'.json');fn.write_text(json.dumps(s));filaments.append(str(fn))
process=q/'process.json'
s=json.loads((scratch/'qa/02/process.json').read_text())
s['enable_support']='0'
process.write_text(json.dumps(s))
outname='Mona - prewired case and accessories.3mf'
cmd=[cli,'--datadir',str(q/'config'),'--load-settings',str(preset/'machine.json')+';'+str(process),'--load-filaments',';'.join(filaments),'--filament-colour',';'.join(colors),'--orient','0','--arrange','0','--load-assemble-list',str(q/'list.json'),'--slice','0','--outputdir',str(q),'--export-3mf',outname]
with (q/'slicer.log').open('w') as f:r=subprocess.run(cmd,cwd=q,stdout=f,stderr=subprocess.STDOUT)
print('Return code',r.returncode,flush=True)
res=json.loads((q/'result.json').read_text());print(res.get('error_string'))
for a in res.get('sliced_plates',[]): print(a['id'],len(a['objects']),a['warning_message'],a['total_predication'],a['filaments'])
