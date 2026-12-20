"""Shaft-side hole map and a section through one blind mounting boss."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent.parent))
import encoder_mount as mount
img = Image.new('RGB',(1500,830),'#f7f2e9')
d = ImageDraw.Draw(img)
font_dir = Path('/System/Library/Fonts/Supplemental')
def text(x,y,s,size=26,color='#382f30',bold=False):
    font = ImageFont.truetype(str(font_dir/('Arial Bold.ttf' if bold else 'Arial.ttf')),size)
    d.text((x,y),s,font=font,fill=color,stroke_width=0)
ink, rose, orange, pcb, grey = '#382f30','#a43b65','#c95820','#3d5257','#68636a'
def rect(box,fill,r=0,outline=None,w=1):
    d.rounded_rectangle(box,r,fill=fill,outline=outline,width=w)
def line(coords,c=ink,w=3):
    d.line(coords,fill=c,width=w,joint='curve')
def disk(x,y,r,fill,outline=None,w=1):
    d.ellipse((x-r,y-r,x+r,y+r),fill=fill,outline=outline,width=w)
text(65,42,'Mona’s concealed dial mount',55,bold=True)
text(67,118,'KY-040 encoder   /   Keyboard base',26,grey)
rect((55,190,726,762),'#fffdf7',29)
rect((749,190,1444,762),'#fffdf7',29)
text(85,218,'Board seen from the shaft side',32,bold=True)
text(85,268,'Hold the five pins pointing down, as in the reference photo.',22,grey)
sx,sy,scale = 401,469,12
x0,y0=sx-10.45*scale,sy-10.45*scale
rect((x0,y0,x0+18.6*scale,y0+26.1*scale),pcb,8)
for i in range(5):
    px=sx+(i-2)*2.54*scale
    rect((px-4,y0+25*scale,px+4,y0+26.1*scale+36),'#c49860',2)
rect((sx-72,sy-72,sx+72,sy+72),'#b8b8ae',8)
disk(sx,sy,45,'#d9d6c8','#888981',4)
disk(sx,sy,30,'#f4f0de','#acaca1',3)
holes=[(sx-x*scale,sy+y*scale) for x,y in mount.HOLES]
for x,y in holes:
    disk(x,y,21,'#fbe5ed')
    disk(x,y,14,'#fffaf3',rose,5)
for y in [holes[0][1],holes[1][1]]:
    line([(232,y),(276,y)],rose,2)
line([(239,holes[0][1]),(239,holes[1][1])],rose,3)
text(90,475,'≈ 13.8 mm',23,rose,True)
line([(holes[1][0]+17,holes[1][1]),(520,holes[1][1]),(544,holes[1][1]+21)],rose,3)
text(519,611,'Mounting',23,rose,True)
text(519,641,'holes',23,rose,True)
text(314,708,'GND',19,ink,True)
text(431,708,'CLK',19,ink,True)
text(780,218,'One screw in section',32,bold=True)
text(780,268,'Both screws enter from inside the keyboard.',22,grey)
cx=1005
rect((792,344,1217,375),'#dfc7a2')
rect((cx-35,370,cx+35,496),'#dfc7a2')
rect((cx-9,411,cx+9,498),'#fffdf7')
rect((816,496,1198,514),pcb)
rect((cx-15,496,cx+15,514),'#fffdf7')
rect((cx-29,515,cx+29,521),'#99958f')
rect((cx-9,437,cx+9,525),'#b9b6b1',1,'#6c6770',2)
for ny in range(441,493,7):
    line([(cx-8,ny+4),(cx+8,ny)],'#706e6e',2)
rect((cx-25,522,cx+25,542),'#979498',7,'#65616a',2)
for y,txt in [(349,'Cream deck'),(411,'Blind pilot'),(491,'Encoder PCB'),(529,'M2 screw')]:
    start = {349:1218,411:cx+14,491:1199,529:cx+26}[y]
    line([(start,y+8),(1229,y+8)],grey,2)
    text(1241,y-5,txt,20,ink)
line([(cx,641),(cx,566)],rose,5)
d.polygon([(cx,554),(cx-10,573),(cx+10,573)],fill=rose)
text(1050,599,'Driver enters through',22,rose,True)
text(1050,630,'the open floor',22,rose,True)
text(780,700,'The posts are part of the cream shell.',22,grey)
text(64,786,'Hole centres estimated from the photos. Check the small printed mount against your board.',21,grey)
img.save(here/'Encoder mounting guide.png')
