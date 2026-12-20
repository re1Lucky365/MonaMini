"""Draw the side section from the same millimetre datums used in the fit study."""
from math import sin, cos, radians
from pathlib import Path
import subprocess
p=Path(__file__).resolve().parent
out=p.parents[1]/'outputs/Mona 3.5-inch retro case'
scale=2.9
def page(y,z):
    return (93+scale*y,565-scale*z)
def panel(y,z):
    a=radians(82)
    return (59+y*cos(a)-z*sin(a),79+y*sin(a)+z*cos(a))
def deck(y,z):
    a=radians(15)
    return (y*cos(a)-z*sin(a),23+y*sin(a)+z*cos(a))
def coords(pl):
    return ' '.join(f'{x:.1f},{y:.1f}' for x,y in pl)
lines=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="715" viewBox="0 0 900 715"><rect width="900" height="715" fill="#f6f4ec"/><g font-family="Arial, sans-serif" fill="#24382e">']
def label(x,y,t,size=16,bold=False):
    lines.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{700 if bold else 400}">{t}</text>')
def poly(points,fill,edge,width=2):
    lines.append(f'<polygon points="{coords([page(*q) for q in points])}" fill="{fill}" stroke="{edge}" stroke-width="{width}" stroke-linejoin="round"/>')
def block(transform,y0,y1,z0,z1,fill,edge):
    poly([transform(y0,z0),transform(y1,z0),transform(y1,z1),transform(y0,z1)],fill,edge)
def mark(at,ty,title,sub):
    x,y=page(*at)
    lines.append(f'<polyline points="{coords([(x,y),(x+14,y),(559,ty-5),(580,ty-5)])}" fill="none" stroke="#66776a" stroke-width="1.4"/><circle cx="{x}" cy="{y}" r="3" fill="#344839"/>')
    label(591,ty,title,21,True);label(591,ty+23,sub,15)
label(53,51,'Inside the 3.5-inch Mona',32,True)
label(54,81,'Side view  /  front at left  /  rear at right',17)
poly([(0,0),(116,0),(116,29),(62,29),(54,37.47),(0,23)],'#e7d8bc','#5a655a')
poly([(0,0),(116,0),(116,2.8),(0,2.8)],'#879685','#526251')
for k in (17,36.05):
    block(deck,k-8.9,k+8.9,2.,10.5,'#e8decd','#737263')
    block(deck,k-6.7,k+6.7,-5,2.,'#c8cfbc','#687963')
block(panel,-54.5,-40,-35.8,-8.2,'#e6d8c1','#797260')
outline=[(-38.5,0),(38.5,0),(40,-2),(40,-37),(36,-52),(37.5,-54.6),(40,-61),(40,-82.8),(39,-85),(-39,-85),(-40,-82.8),(-40,-61),(-37.5,-54.6),(-36,-52),(-40,-37),(-40,-2)]
poly([panel(*q) for q in outline],'#d9e3cc','#596a5c')
block(panel,-28.9,28.1,-2.4,-1.2,'#324b3a','#394b3d')
block(panel,-25,24,-8,-2.4,'#b0c5a8','#667561')
block(panel,12,17,-23.6,-8,'#acc7b0','#58765e')
block(panel,-28,28,-25.2,-23.6,'#5e8b76','#4c715f')
block(panel,-35,35,-54.6,-52,'#a6ba9e','#62745f')
block(panel,-22.5,22.5,-79.3,-58.3,'#444e47','#3e4840')
for yy in [-16,-9,-2,5,12]:
    block(panel,yy,yy+2,-84.7,-82.3,'#89938b','#89938b')
block(lambda y,z:(y,z),63.5,84.5,8.5,9.5,'#47765d','#46674f')
mark(panel(22,-2),150,'3.5-inch landscape LCD','480 × 320 pixels, mounted on GPIO')
mark(panel(14,-24.4),249,'Raspberry Pi 5','Mounted on the removable carrier')
mark(panel(-3,-69),343,'One enclosed speaker','Rear-facing, behind the Pi')
mark((74,9),529,'Pico 2','Inside the keyboard base')
label(54,645,'The drawing uses the 24 mm nominal Pi-to-glass stack. Check it on your assembly.',16)
lines.append('</g></svg>')
f=p/'checks/landscape/layout.svg';f.write_text(''.join(lines))
subprocess.run(['/usr/bin/sips','-s','format','png',str(f),'--out',str(out/'Internal layout.png')],check=True)
