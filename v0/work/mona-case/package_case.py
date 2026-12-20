from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys,shutil,json,hashlib
from PIL import Image,ImageFont,ImageDraw
stage,output=map(Path,sys.argv[1:3]); files=stage/'eight-exports'
output.mkdir(parents=True,exist_ok=True)
hero=output/'Mona eight-key desktop.png'; ports=output/'Mona connector view.png'
step=output/'Mona eight-key enclosure.step'; archive=output/'Mona eight-key print files.zip'
shutil.copy2(stage/'eight-front.png',hero);shutil.copy2(files/'Mona desktop enclosure.step',step)
original=Image.open(stage/'eight-connector-side.png').convert('RGB')
k=.83
img=Image.new('RGB',(1230,820),'#f2f1ea');draw=ImageDraw.Draw(img)
fontdir=Path('/System/Library/Fonts/Supplemental')
def font(size,bold=False): return ImageFont.truetype(str(fontdir/('Arial Bold.ttf' if bold else 'Arial.ttf')),size)
draw.text((32,20),'Mona  /  Connector access',font=font(31,True),fill='#27382d')
origin=(16,82); img.paste(original.resize((round(original.width*k),round(original.height*k)),Image.Resampling.LANCZOS),origin)
labels=[('USB-C power','Top opening also clears','the micro-HDMI ports.'),('USB microphone','Open left side exposes','the microphone head.'),('USB-A to Pico','The lead loops freely','outside the case.'),('Pico micro-USB','Separate opening in','the keyboard base.')]
for i,(pos,text) in enumerate(zip(json.loads((stage/'port-markers.json').read_text()),labels)):
    x,y=origin[0]+k*pos[0],origin[1]+k*pos[1]
    dx,dy=[(24,-22),(-24,-24),(-25,23),(18,23)][i];tx,ty=x+dx,y+dy
    draw.line((x,y,tx,ty),fill='white',width=4);draw.ellipse((tx-13,ty-13,tx+13,ty+13),fill='#2d5146',outline='white',width=2)
    draw.text((tx,ty),str(i+1),font=font(14,True),anchor='mm',fill='white')
    row=175+128*i
    draw.text((953,row),f'{i+1:02d}',font=font(15,True),fill='#61816c')
    draw.text((953,row+22),text[0],font=font(24,True),fill='#29382e')
    draw.text((953,row+60),text[1]+'\n'+text[2],font=font(17),fill='#43524b',spacing=5)
draw.text((32,790),'Plug shapes are approximate. Compare your actual overmoulds with the openings before printing.',font=font(15),fill='#4a5650')
img.save(ports)
with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=8) as z:
    for name in ('keyboard-shell','base-cover','monitor-shell','screen-trim','pi-carrier','pi-spacer-print-four','switch-fit-test'):
        z.write(files/(name+'.stl'),'Print/'+name+'.stl')
    z.write(step,'CAD/Mona eight-key enclosure.step')
    z.write(stage/'model.py','CAD/model.py')
    z.write(stage/'Assembly.txt','Assembly and fit.txt')
    z.write(hero,'Preview/Assembled.png');z.write(ports,'Preview/Connectors.png')
with ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist())==12
    assert z.read('Print/keyboard-shell.stl')==(files/'keyboard-shell.stl').read_bytes()
print('Verified package',len(z.namelist()),'entries',archive.stat().st_size)
