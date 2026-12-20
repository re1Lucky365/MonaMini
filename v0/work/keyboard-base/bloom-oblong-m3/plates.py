from pathlib import Path
import json,os,subprocess,sys,shutil
tmp=Path(sys.argv[1]);o=Path(os.environ['dest']);c=Path(os.environ['cad'])
preset=c/'checks/tall-crt/Cream monitor shell and bezel'
q=tmp/'multi';q.mkdir(exist_ok=True)
cli='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
def part(n):return next((o/'Print').glob(n+' *.stl'))
sp=o/'Reuse - original case/Monitor/Pi spacer - print four.stl'
lat=o/'Reuse - original case/Keyboard/Orange sliding latch.stl'
plates=[
 ("Cream - Pi carrier, 2 frames and 4 spacers", [part('03'),part('01'),part('01'),sp,sp,sp,sp],[(128,135),(45,128),(211,128),(105,77),(121,77),(137,77),(153,77)]),
 ("Pink - screen bezel",[part('05')],[(128,128)]),
 ("Orange - flower and sliding latch",[part('06'),lat],[(128,148),(128,120)])]
assembly=[]
for idx,(name,items,xy) in enumerate(plates):
 objs=[]
 for j,(path,(x,y)) in enumerate(zip(items,xy)):
    local=q/(('Speaker frame '+str(j)+'.stl') if idx==0 and j in (1,2) else ('Pi spacer '+str(j-2)+'.stl') if idx==0 and j>2 else path.name)
    shutil.copyfile(path,local)
    objs.append(dict(path=str(local),count=1,filaments=[idx+1],assemble_index=[0],pos_x=[x],pos_y=[y],pos_z=[0],print_params={}))
 assembly.append(dict(plate_name=name,need_arrange=False,plate_params={},objects=objs))
(q/'list.json').write_text(json.dumps(dict(plates=assembly)))
colors=['#F5DEB8','#F5A5BD','#FF803C']
filaments=[]
for idx,col in enumerate(colors):
 s=json.loads((preset/'filament.json').read_text());s['filament_colour']=[col];fn=q/('pla'+str(idx)+'.json');fn.write_text(json.dumps(s));filaments.append(str(fn))
process=tmp/'qa/04/process.json'
outname='Mona - Pi carrier, speakers and trim.3mf'
cmd=[cli,'--datadir',str(q/'config'),'--load-settings',str(preset/'machine.json')+';'+str(process),'--load-filaments',';'.join(filaments),'--filament-colour',';'.join(colors),'--orient','0','--arrange','0','--load-assemble-list',str(q/'list.json'),'--slice','0','--outputdir',str(q),'--export-3mf',outname]
with (q/'slicer.log').open('w') as f:r=subprocess.run(cmd,cwd=q,stdout=f,stderr=subprocess.STDOUT)
print('Return code',r.returncode,flush=True)
res=json.loads((q/'result.json').read_text());print(res.get('error_string'))
for a in res.get('sliced_plates',[]): print(a['id'],len(a['objects']),a['warning_message'],a['total_predication'],a['filaments'])
