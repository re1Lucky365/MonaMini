"""Package the compatible upper and lower parts without legacy dock hardware."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from PIL import Image,ImageDraw,ImageFont
import trimesh

root=Path(__file__).resolve().parents[3]/'outputs/Mona 3.5-inch retro case'
out=root/'Mona - integrated CRT keyboard'
upper=root/'Tall CRT - lift-off Pi housing'
keyboard=root/'Left knob - inset screw-on floor'
sheet=Image.new('RGB',(1510,666),'#faf7f2')
draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',27)
for x,filename,title in [(4,'Assembled.jpg','Monitor seated in the keyboard'),
                          (758,'Keyboard and cradle.jpg','One-piece keyboard and monitor cradle')]:
    draw.text((x+16,13),title,font=font,fill='#3c332e')
    frame=Image.open(out/filename).convert('RGB').resize((748,598),Image.Resampling.LANCZOS)
    sheet.paste(frame,(x,60))
preview=out/'Mona - integrated keyboard.jpg'
sheet.save(preview,quality=94)
files={'Keyboard/'+p.name:p for p in out.glob('*.stl')}
p=keyboard/'04 Spring-grip D knob.stl'
files['Keyboard/'+p.name]=p
for name in ('01 Tall CRT monitor shell','02 Recessed screen bezel','03 Pink screen outline','04 Orange chin badge',
             'Pi carrier','Rear speaker cup','Pi spacer - print four','Optional 1mm shim'):
    p=upper/(name+'.stl');files['Monitor/'+p.name]=p
assert len(files)==12
for name,p in files.items():
    mesh=trimesh.load_mesh(p)
    assert mesh.is_volume and len(mesh.split(only_watertight=False))==1 and abs(mesh.bounds[0,2])<.005,name
files.update({p.name:p for p in (out/'Assembly.txt',preview)})
archive=out/'Matched enclosure STLs.zip'
with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=6) as z:
    for name,p in files.items(): z.write(p,name)
with ZipFile(archive) as z:
    assert z.testzip() is None
    for name,p in files.items(): assert z.read(name)==p.read_bytes()
print('Verified',len(files)-2,'STLs and the linked build files.')
