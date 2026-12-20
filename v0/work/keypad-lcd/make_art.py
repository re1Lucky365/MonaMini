"""Draw the key tester at LCD resolution and pack its RGB565 layers."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONTS = Path('/System/Library/Fonts/Supplemental')
PAPER, INK, PINK, RUST = '#fff4e4', '#332a31', '#9a3156', '#ae4e24'
NAMES = ('BACK','UP','UNDO','TALK','LEFT','DOWN','RIGHT','SEND')
SYMBOLS = {'UP':'↑','DOWN':'↓','LEFT':'←','RIGHT':'→'}
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ('Arial Bold.ttf' if bold else 'Arial.ttf')),size)
def label(im,xy,string,size,color=INK,bold=False,anchor='lm'):
    ImageDraw.Draw(im).text(xy,string,font=font(size,bold),fill=color,anchor=anchor)
def block(size):
    return Image.new('RGB',size,PAPER)
def put(bundle,name,im):
    rgb=np.asarray(im).astype(np.uint16)
    pix=((rgb[:,:,0] >> 3)<<11)|((rgb[:,:,1] >> 2)<<5)|(rgb[:,:,2] >> 3)
    bundle.writestr(name,pix.astype('<u2').tobytes())

with ZipFile(ROOT/'art.zip','w',ZIP_DEFLATED) as out:
    base=block((480,320))
    label(base,(16,26),'Keyboard test',27,bold=True)
    label(base,(16,305),'Hold BACK + SEND for 2 seconds to exit',15)
    put(out,'base',base)
    for count in range(9):
        im=block((106,34))
        label(im,(102,17),f'{count} / 8',23,PINK,True,'rm')
        put(out,f'count{count}',im)
    for state,main,small in [
        ('waiting','Waiting for Pico','Connect the keypad to the Pi by USB.'),
        ('ready','Try a key','Press all eight, in any order.'),
        *[(name,name,'Press each key once.') for name in NAMES],
        *[('done'+name,name,'All eight keys registered.') for name in NAMES],
    ]:
        im=Image.new('RGB',(448,75),'#513244')
        label(im,(14,25),main,30,'#fff5e8',True)
        label(im,(15,56),small,16,'#fce1dc')
        put(out,'status'+state,im)
    for i,name in enumerate(NAMES):
        for state,fill,fg,border in [('idle','#f4e1d1',INK,'#b99886'),
                                    ('seen','#d4e6cd','#234535','#779976'),
                                    ('held','#a7355d','#fff7eb','#a7355d')]:
            im=block((106,60)); d=ImageDraw.Draw(im)
            d.rounded_rectangle((0,0,105,59),9,fill=fill,outline=border,width=2)
            label(im,(8,11),str(i+1),12,fg,True)
            label(im,(53,32),SYMBOLS.get(name,name),29 if name in SYMBOLS else 19,fg,True,'mm')
            put(out,f'k{i}{state}',im)
