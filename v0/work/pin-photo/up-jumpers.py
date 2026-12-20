from pathlib import Path
from html import escape
s = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="360" viewBox="0 0 1080 360"><rect width="1080" height="360" fill="#ffffff"/>']
def label(x,y,v,size=21,color="#183748",bold=False,anchor="middle"):
    s.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Arial" font-weight="{700 if bold else 400}" font-size="{size}" fill="{color}">{escape(str(v))}</text>')
def rect(x,y,w,h,fill,r=4):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>')
def path(d,stroke,width):
    s.append(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>')
def x(pin):
    return 1000 - 48*((pin-1)//2)
rect(17,16,1046,327,'#e7f1f4',22)
label(77,61,'EARPHONE jack',21,bold=True,anchor='start')
label(998,61,'BUTTON',21,bold=True,anchor='end')
orange,blue='#b84a19','#145c9c'
for a,b,color,top in [(3,29,orange,106),(5,31,blue,153)]:
    rect(x(a)-3, top-3, 6, 225-top, color, 2)
    rect(x(b)-3, top-3, 6, 225-top, color, 2)
    rect(x(b)-3, top-3, x(a)-x(b)+6, 6, color, 2)
    mid=(x(a)+x(b))//2
    rect(mid-70,top-19,140,34,'#e7f1f4')
    label(mid,top+7,f'{a} to {b}',24,color,True)
label(1004,190,'Pin 1',16,bold=True)
rect(999,196,2,16,'#526b75')
rect(62,211,963,101,'#243742',7)
for i in range(20):
    for row in range(2):
        n=1+2*i+row
        xx,yy=x(n),(237,283)[row]
        color=orange if n in (3,29) else blue if n in (5,31) else '#3a525d'
        rect(xx-20,yy-17,40,34,color,6)
        label(xx,yy+7,n,19,'#ffffff' if n in (1,3,5,29,31) else '#cbd7dc',True)
label(540,335,'Outside edge of the audio HAT',16,'#45606d')
s.append('</svg>')
Path('work/pin-photo/up-jumpers.svg').write_text(''.join(s))
