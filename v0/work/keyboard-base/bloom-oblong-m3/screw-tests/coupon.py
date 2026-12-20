"""Mona screw test plate. 3 sizes x 3 allowances. All dimensions in mm.
Usage: python3 coupon.py output_folder  (build123d 0.14, numpy and trimesh).
The printed threads are enlarged right-hand profiles, not a tapped ISO fit class.
"""
from build123d import *
import os,sys,math
from pathlib import Path
import trimesh
import numpy as np
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
name='Mona - screw fit tests'
H=4.08
base=1.32
families=[('M2.5',2.5,.45,(.06,.12,.18)),('M3',3.,.50,(.08,.14,.20)),('M4',4.,.70,(.10,.16,.22))]
cols=[-5,8,21]
rows=[8.5,-3.5,-15.5]
def cy(x,y,a,b,r):
    return Pos(x,y,a)*Cylinder(r,b-a,align=(Align.CENTER,Align.CENTER,Align.MIN))
def cn(a,b,r,R):
    return Pos(0,0,a)*Cone(r,R,b-a,align=(Align.CENTER,Align.CENTER,Align.MIN))
def bore(dia,step,offset):
    rad=dia/2.
    low=rad-5*math.sqrt(3)*step/16+offset
    root=rad+offset
    r0=low-.045
    h=step/16
    b=h+(root-r0)/math.sqrt(3)
    # Match the M4 quick check and frame entry phase at Z=4.08.
    bottom=-.8
    start=-7.8+10*.7 if dia==4 else -.62
    turns=math.ceil((H+.35-start)/step)
    path=Helix(step,turns*step,root,center=(0,0,start))
    section=Plane.XZ*Polygon((r0,start-b),(root,start-h),(root,start+h),(r0,start+b),align=None)
    cut=sweep(section,path=path,is_frenet=True)
    inner=cy(0,0,bottom-.4,H+1.8,low)
    z=H-.8 if dia==4 else H-.57
    lead=cn(z,H+.08,low-.05,rad+(.63 if dia==4 else .50))
    exit=cn(-.05,.57,rad+.5,low-.05 if dia!=4 else 1.70)
    tool=inner.fuse(cut,lead,exit)
    assert tool.is_valid and len(tool.solids())==1
    return tool
def letters(x,y,word,height):
    font='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    sk=Text(word,font_size=height,font='Arial',font_style=FontStyle.BOLD,font_path=font if Path(font).exists() else None)
    centre=sk.bounding_box().center()
    return Pos(x-centre.X,y-centre.Y,base-.55)*extrude(sk,amount=.85)
def generate():
    s=extrude(RectangleRounded(56,44,3.4),amount=base)
    for (word,dia,step,options),y in zip(families,rows):
        s-=letters(-18.75,y,word,5.35)
        for idx,(x,allow) in enumerate(zip(cols,options)):
            print('post',word,'ABC'[idx],flush=True)
            s+=cy(x,y,base-.15,H,3.6 if dia==4 else 3.65)
            s-=Pos(x,y,0)*bore(dia,step,allow)
    for x,k in zip(cols,'ABC'):s-=letters(x,17.7,k,6.0)
    # Three dots on the left are skipped to avoid confusing the column legend.
    s=s.clean()
    assert s.is_valid and len(s.solids())==1
    export_stl(s,out/(name+'.stl'),tolerance=.006,angular_tolerance=.094)
    m=trimesh.load_mesh(out/(name+'.stl'))
    print(m.extents,len(m.faces),m.is_volume,m.body_count, m.euler_number,flush=True)
    assert m.is_volume and m.body_count==1 and abs(m.volume/s.volume-1)<.003
    assert m.euler_number==2-2*9 and np.allclose(m.extents,[56,44,H],atol=.0002)
    export_step(s,out/(name+'.step'))
    print('OK',flush=True)
if __name__=='__main__':generate()
