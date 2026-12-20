from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
qa=Path(__file__).parent
out=Path('outputs/Mona 3.5-inch retro case/Left knob - inset screw-on floor')
points=json.loads((qa/'mount-points.json').read_text())
assembled=Image.open(out/'Mona - left knob.png').convert('RGB')
base=Image.open(qa/'mount-base.png').convert('RGB')
d=ImageDraw.Draw(base)
pink='#aa275b'
orange='#bc501b'
for x,y in points['holes']:
    d.ellipse((x-15,y-15,x+15,y+15),outline='white',width=6)
    d.ellipse((x-15,y-15,x+15,y+15),outline=pink,width=3)
x,y=points['harness'][0]
d.line(((x-48,y-8),(x-9,y)), fill='white',width=7)
d.line(((x-48,y-8),(x-9,y)), fill=orange,width=4)
d.ellipse((x-6,y-6,x+6,y+6), fill=orange,outline='white',width=2)
sheet=Image.new('RGB',(1580,748),'#faf7f2')
s=ImageDraw.Draw(sheet)
def font(name,size):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/'+name+'.ttf',size)
heading=font('Arial Bold',30)
caption=font('Arial',22)
s.text((30,19),'Pi housing on the keyboard',font=heading,fill='#2d2927')
s.text((814,19),'Keyboard mounting points',font=heading,fill='#2d2927')
sheet.paste(assembled.resize((760,608),Image.Resampling.LANCZOS),(22,72))
sheet.paste(base.resize((760,608),Image.Resampling.LANCZOS),(800,72))
s.text((30,700),'3.5-inch landscape screen, Pi 5 and rear speaker cup',font=caption,fill='#3c3430')
s.ellipse((815,704,834,723),outline=pink,width=3)
s.text((846,699),'M3 monitor screw holes',font=caption,fill='#3c3430')
s.ellipse((1152,704,1171,723),fill=orange)
s.text((1184,699),'Wiring to the Pi',font=caption,fill='#3c3430')
sheet.save(out/'Pi housing and keyboard mounts.png',optimize=True)
sheet.thumbnail((790,374),Image.Resampling.LANCZOS)
sheet.save(qa/'mount-sheet-small.jpg')
