from pathlib import Path
import html
s=['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="468" viewBox="0 0 840 468"><rect width="840" height="468" fill="white"/><g font-family="Helvetica, Arial, sans-serif">']
def rect(x,y,w,h,color,r=0):
    s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>')
def circ(x,y,r,color):
    s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')
def txt(x,y,content,size=19,color='#152a36',bold=False,anchor='start'):
    s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{html.escape(content)}</text>')
def line(x,y,xx,yy,color):
    s.append(f'<path d="M{x} {y} L{xx} {yy}" stroke="{color}" stroke-width="2.5" fill="none"/>')
red='#bd3028';gray='#536270';yellow='#ffe079';blue='#1769b3'
txt(24,31,'HAT · printed side up, as in the reference photo',23,bold=True)
rect(37,47,760,140,'#154761',10)
txt(70,77,'Waveshare',21,'white',True)
txt(553,77,'WM8960 Audio HAT',20,'white',True)
circ(60,163,12,'white')
rect(81,94,690,78,'#27313a',4)
for i in range(20):
    x=91+34*i
    for j in range(2):
        y=104+34*j
        rect(x,y,23,23,'#12191e',2)
        if i<3:
            n=2*i+j+1
            clr={1:'#64727b',2:red,3:yellow,4:'#64727b',5:blue,6:gray}[n]
            rect(x-1,y-1,25,25,clr,3)
            txt(x+11.5,y+17,str(n),17,'#242000' if n==3 else 'white',True,'middle')
txt(37,213,'Use these first three pairs at the left end, directly under the logo.',19)
txt(24,254,'Pico 2 · USB socket on the left, as in the reference photo',23,bold=True)
rect(86,278,695,146,'#236148',9)
rect(32,318,67,64,'#c2ccd2',6)
txt(65,355,'USB',17,'#20313b',True,'middle')
for i in range(20):
    x=111+33*i
    for j in range(2):
        y=(295,405)[j]; n=40-i if j==0 else i+1
        clr={40:red,6:yellow,7:blue,8:gray}.get(n)
        circ(x,y,10,'#dfbd77');circ(x,y,5.6,'#1d372d')
        if clr:
            circ(x,y,14,clr)
            txt(x,y+5,str(n),14,'#242000' if n==6 else 'white',True,'middle')
txt(111,333,'40 · VBUS',16,'white',True)
txt(473,359,'Pico 2',28,'#e2f4e4',True)
txt(38,452,'The numbers are physical pins. Count the small holes starting at the USB end.',17)
s.append('</g></svg>')
Path('work/pin-photo/wired-layout.svg').write_text(''.join(s))
