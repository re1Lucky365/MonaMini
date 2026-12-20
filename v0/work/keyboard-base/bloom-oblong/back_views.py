"""Rear elevation generated from the same cutters and installed screw centres as the three prints."""
from vents import *
from pathlib import Path
import os
dest=Path(os.environ["dest"])/'Preview'
out=['''<svg xmlns="http://www.w3.org/2000/svg" width="1710" height="684" viewBox="0 0 427.5 171">
<defs>
<linearGradient id="ivory" x1="0" y1="0" x2=".6" y2="1">
<stop stop-color="#fff3df"/><stop offset="1" stop-color="#ecd6bb"/>
</linearGradient>
<linearGradient id="steel" x1=".2" y1="0" x2=".8" y2="1">
<stop stop-color="#faf5ed"/><stop offset=".7" stop-color="#9f9184"/><stop offset="1" stop-color="#74675e"/>
</linearGradient>
</defs>
<rect width="427.5" height="171" rx="9" fill="#f5e9e1"/>''']
for idx,name in enumerate(choices):
    xx=75.75+138*idx
    out.append(f'<g transform="translate({xx} 72)">')
    for w,h,y,fill,r in [(114,115.2,2.4,'#decabc',9.5),(114,115.2,0,'#b99d84',9.5),(113.8,115.0,-.24,'#fff7e9',9.4),(112.6,113.8,0,'url(#ivory)',8.8)]:
        out.append(f'<rect x="{-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>')
    for u in (-39.75,0,39.75):
        for v in (-53.15,53.15):
            out.append(f'<g transform="translate({u},{v})"><circle r="2.94" fill="#857260"/><circle r="2.42" fill="url(#steel)"/><path fill="#594f47" d="M-1.2 0L-.6 -1.04H.6L1.2 0L.6 1.04H-.6Z"/></g>')
    for u,v,l,w,a in pattern(name):
        out.append(f'<g transform="translate({-u} {-v}) rotate({a})"><rect x="{-l/2}" y="{-w/2}" rx="{w/2}" width="{l}" height="{w}" fill="#403632" stroke="#fff9ed" stroke-width=".34"/><rect x="{-l/2}" y="{-w/2}" rx="{w/2}" width="{l}" height="{w}" fill="#423632" stroke="#a08a78" stroke-width=".19"/></g>')
    out.append(f'<text x="0" y="74" font-family="Helvetica" font-size="7.4" font-weight="bold" fill="#4b3831" text-anchor="middle">{name}</text>')
    out.append(f'<text x="0" y="84" font-family="Helvetica" font-size="4.9" fill="#8e5b48" text-anchor="middle">{round(area(name))} mm² open area</text></g>')
out.append('</svg>')
(dest/'12 Back panels.svg').write_text(''.join(out))
