"""Draw a review sheet from the native board data. Copper shown before ground fills."""
import json
from pathlib import Path
from html import escape
from layout import OUT,PROFILE,PARTS,PADS
r=json.loads(Path(__file__).with_name('routes.json').read_text())
ink='#183033'
green='#105048'
cream='#fffcf1'
peach='#f9b49f'
body='#f6f2e8'
gold='#ffd482'
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="954" viewBox="0 0 1440 954">','<rect width="1440" height="954" fill="'+body+'"/>']
a=s.append
def label(x,y,txt,f,c=ink,weight=500,align='start',space=0):
 a(f'<text x="{x}" y="{y}" font-family="Helvetica Neue, Arial, sans-serif" font-weight="{weight}" font-size="{f}" fill="{c}" text-anchor="{align}" letter-spacing="{space}">{escape(txt)}</text>')
def rect(x,y,w,h,bg,rad=0,stroke='none',sw=0):
 a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rad}" fill="{bg}" stroke="{stroke}" stroke-width="{sw}"/>')
def dot(x,y,r,c):
 a(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
def line(p,c,t,closed=False):
 coords=' '.join(f'{x},{y}' for x,y in p)
 tag='polygon' if closed else 'polyline'
 fill=green if closed else 'none'
 a(f'<{tag} points="{coords}" fill="{fill}" stroke="{c}" stroke-width="{t}" stroke-linejoin="round" stroke-linecap="round"/>')
label(75,61,'MONA     /     CLASSIC FOUR',18,green,700,space=3)
label(75,125,'Keyboard and audio PCB',54,ink,700)
rect(1067,57,300,53,'#ffe0cf',26)
label(1217,91,'A0    /    DESIGN REVIEW',18,'#8b3d29',700,'middle',1)
label(77,176,'Switch side up    ·    92 × 43 mm    ·    Two copper layers    ·    22 mm key spacing',23)
a('<g transform="translate(76 229) scale(14)">')
line(PROFILE,ink,.21,True)
for side in [1,0]:
 for net,L,p,w in r['tracks']:
  if side==L:line(p,['#41caa9','#659ec6'][L] if net!='AMP_5V' else '#e67449',w)
for x,y,n in r['vias']:
 dot(x,y,.325,gold)
 dot(x,y,.15,ink)
for ref,n,net,x,y,d,hole in PADS:
 if n:dot(x,y,d/2,gold if net!='AMP_5V' else '#ff976f')
 dot(x,y,hole/2,ink)
 dot(x,y,hole/2-.07,body)
for key,(name,x,y,_) in PARTS.items():
 if not key.startswith('SW'):continue
 rect(x-7.5,y-7.5,15,15,'none',.65,'#b9ded0' if key!='SW8' else '#8faea4',.095)
 rect(x-4.7,y+3.5,9.4,2.65,peach if key=='SW4' else cream,1.3)
 label(x,y+5.35,name[3:].upper(),1.45,ink,700,'middle',.08)
for t,x in [('DIAL',8.08),('MIC',25.35),('LEFT AMP',51.5),('RIGHT AMP',73.5),('5V',87.27)]:
 rect(x-len(t)*.46-.36,.26,len(t)*.92+.72,1.51,ink,.55)
 label(x,1.38,t,1.12,cream,700,'middle',.09)
rect(2.2,21.65,21.25,3,ink,1.5)
label(12.825,23.65,'MONA    /    A0',1.45,cream,700,'middle',.12)
rect(32,20.2,39.25,2.13,ink,1)
label(51.625,21.75,'USB LEFT    /    PICO 2 BELOW',1.22,cream,700,'middle',.12)
a('</g>')
for x,t,c in [(79,'Front copper','#23997e'),(303,'Back copper','#548ebb'),(532,'Amp supply','#e67449'),(740,'Plated pads','#d49832')]:
 dot(x+7,888,7,c)
 label(x+29,895,t,20,ink,600)
label(1364,895,'Before ground fills    /    Preview only',20,'#5d6969',500,'end')
a('</svg>')
(OUT/'Board preview.svg').write_text('\n'.join(s))
