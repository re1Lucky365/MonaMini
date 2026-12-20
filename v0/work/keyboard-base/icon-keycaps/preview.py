"""Draw a top three-quarter view from the exact printable meshes."""
import sys
from pathlib import Path
import numpy as np,trimesh
from PIL import Image,ImageDraw,ImageFilter
root=Path(sys.argv[1])
S=2; size=(940*S,465*S)
im=Image.new('RGB',size,(253,248,239))
cam=np.array([.07,-.30,.951]);cam/=np.linalg.norm(cam)
sx=np.array([1,0,-cam[0]/cam[2]]);sx/=np.linalg.norm(sx);sy=np.cross(cam,sx)
light=np.array([-.4,-.5,.77]);light/=np.linalg.norm(light)
for i,path in enumerate(sorted((root/'models').glob('*.stl'))):
    mesh=trimesh.load_mesh(path);verts=mesh.vertices
    cx,cy=158+(i%4)*206,140+(i//4)*201
    scale=9.35
    xy=np.c_[cx+verts@sx*scale,cy-verts@sy*scale]*S
    shadow=Image.new('L',size,0);sd=ImageDraw.Draw(shadow)
    sd.rounded_rectangle([(cx-83)*S,(cy-75)*S,(cx+85)*S,(cy+87)*S],radius=18*S,fill=65)
    im.paste((87,50,49),(0,0,*size),shadow.filter(ImageFilter.GaussianBlur(7*S)))
    dr=ImageDraw.Draw(im)
    depth=mesh.triangles_center@cam
    for j in np.argsort(depth):
        n=mesh.face_normals[j]
        if n@cam < .00001:continue
        xyz=mesh.triangles_center[j]
        # Recesses receive less ambient light than the open face.
        pocket=abs(xyz[0])<5 and abs(xyz[1])<5 and 8.755<xyz[2]<9.366
        brightness=(.70+.30*max(0,n@light))*(.80 if pocket else 1)
        rgb=np.clip(np.array([255,175,199])*brightness,0,255).astype(int)
        dr.polygon([tuple(p) for p in xy[mesh.faces[j]]],fill=tuple(rgb))
im.resize((940,465),Image.Resampling.LANCZOS).save(root/'Keycap icons.png')
