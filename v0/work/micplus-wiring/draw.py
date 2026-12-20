from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from collections import Counter

W,H = 1160,1230
img=Image.new('RGB',(W,H),'#f6f6ef')
d=ImageDraw.Draw(img)
root=Path('/System/Library/Fonts/Supplemental')
def font(n,bold=False):
    return ImageFont.truetype(str(root/('Arial Bold.ttf' if bold else 'Arial.ttf')),n)
def words(x,y,s,n=22,b=False,c='#163532',anchor='lt'):
    d.text((x,y),s,font=font(n,b),fill=c,anchor=anchor)
def rect(bounds,fill,edge=None,r=12):
    d.rounded_rectangle(bounds,r,fill=fill,outline=edge,width=2)
groups={
  '3.3 V': (1,17), '5 V': (2,4), 'GND': (6,9,14,20,25,30,34,39),
  'BCLK': (12,), 'LRCLK':(35,), 'AMP EN':(36,), 'MIC DATA':(38,), 'SPK DATA':(40,)
}
assert len({p for ps in groups.values() for p in ps})==sum(map(len,groups.values()))==17
labels={p:k for k,v in groups.items() for p in v}
def palette(key):
    if key=='3.3 V': return '#ffe2a0','#644004'
    if key=='5 V': return '#f9c3ac','#692719'
    if key=='GND': return '#d5dfea','#2c4053'
    if key=='OPEN': return '#ffede8','#9b352a'
    if key: return '#a6ddd2','#0c4a3f'
    return '#f7f8f5','#87928f'

words(44,33,'Mona  /  MIC+ V2 jumper map',44,True)
words(45,94,'Match each wire by physical pin number. Leave pin 22 and all unlabelled positions empty.',23)
rect((42,145,566,982),'#ffffff','#d9dfd9')
rect((594,145,1118,982),'#ffffff','#d9dfd9')
def panel(x0,rev):
    center=x0+262
    words(x0+24,169,'MIC+ underside socket' if rev else 'Splitter side header',30,True)
    words(x0+25,214,'Look into the 40 socket holes.' if rev else 'Look at the ends of the 40 pins.',20)
    words(center,264,'PIN 1 / 2 END',17,True,'#4d6860','mt')
    xs=[center-36,center+36]; first=(2,1) if rev else (1,2)
    for i,a in enumerate(first):
        words(xs[i],293,'EVEN' if a==2 else 'ODD',14,True,'#48645b','mt')
    for row in range(20):
        y=316+row*32
        for j,base in enumerate(first):
            pin=base+row*2
            name=labels.get(pin,'OPEN' if pin==22 else '')
            bg,fg=palette(name)
            x=xs[j]
            rect((x-28,y,x+28,y+27),bg, '#a03b30' if pin==22 else ('#26574b' if pin==1 else None),6)
            words(x,y+14,str(pin),18,bool(name),fg,'mm')
            if name:
                align='rm' if j==0 else 'lm'
                words(x-41 if j==0 else x+41,y+14,name,16,True,fg,align)
panel(42,False);panel(594,True)
rect((42,1000,1118,1072),'#e7eee3')
words(62,1017,'Match the marked pin 1 and pin 2 end on each connector before counting.',21,True)
words(62,1047,'The socket view is mirrored. Use the marks on your hardware to orient this drawing.',18)
words(44,1102,'3.3 V / 5 V = power     GND = ground     BCLK / LRCLK = audio clocks',20)
words(44,1136,'AMP EN = amplifier control     MIC DATA = audio to Pi     SPK DATA = audio from Pi',20)
words(44,1175,'Pin 22 (GPIO25) stays open on the audio branch. Keep the screen connected to it.',20,True,'#8a392b')
path=Path('outputs/Mona MIC+ V2 splitter wiring.png'); img.save(path)
img.thumbnail((600,670));img.save('work/micplus-wiring/check.png')
