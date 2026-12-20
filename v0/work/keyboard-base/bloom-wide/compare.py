"""Two shell assemblies, common orthographic scale and shared lighting."""
from pathlib import Path
import sys
q=Path(sys.argv[-1])
src=(Path.cwd()/'plan.py').read_text()
exec(src[:src.index('for n,c in')])
part=src[src.index('for n,c in'):src.index('cd=bpy.data.cameras.new')]
for folder,offset in [(q.parent.parent/'bloom-balanced'/'qa',-82.),(q,82.)]:
    exec(part.replace("str(q/","str(folder/").replace('8.70,-pose','(7.85+offset),-pose'))
cd=bpy.data.cameras.new('Top');cd.type='ORTHO';cd.ortho_scale=342
cam=bpy.data.objects.new('Top',cd);scene.collection.objects.link(cam);cam.location=(0,37.5,400)
scene.camera=cam
scene.world.color=(.085,.069,.065)
for x,y,z,w in [(-30,195,280,1480000),(40,-200,180,810000)]:
    bpy.ops.object.light_add(type='AREA',location=(x,y,z));ob=bpy.context.object
    ob.data.energy=w;ob.data.size=280;ob.rotation_euler=(Vector((0,37,0))-ob.location).to_track_quat('-Z','Y').to_euler()
def ink(rgb):
    m=bpy.data.materials.new('Type');m.use_nodes=True
    nodes=m.node_tree.nodes
    e=nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*rgb,1)
    m.node_tree.links.new(e.outputs[0],nodes.get('Material Output').inputs['Surface'])
    return m
ivory=ink((1.25,1.12,.99));pink=ink((1.38,.51,.69));line=ink((.56,.46,.425))
typeface=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
def text(x,y,string,size,color):
    d=bpy.data.curves.new('Type','FONT');d.font=typeface;d.body=string;d.align_x='CENTER';d.align_y='CENTER';d.size=size
    t=bpy.data.objects.new('Label',d);scene.collection.objects.link(t);t.location=(x,y,95);d.materials.append(color)
def tick(x,y,w,h):
    bpy.ops.mesh.primitive_plane_add(size=1,location=(x,y,95));ob=bpy.context.object;ob.scale=(w,h,1);ob.data.materials.append(line)
for x,w,name,accent in [(-82,130.3,'PREVIOUS',ivory),(82,142.3,'WIDER FRONT',pink)]:
    text(x,110.2,name,7.0,accent)
    for center,y,width in [(x-1.65,95.,114.8),(x,-19.,w)]:
        text(center,y,f'{width:.1f} mm',6.6,ivory)
        for n in [-1,1]:
            tick(center+n*width/2,y,.36,4.)
            tick(center+n*(width/4+9.0),y,width/2-18.,.28)
scene.render.engine='CYCLES';scene.cycles.samples=8;scene.cycles.use_denoising=True
scene.render.resolution_x=1368;scene.render.resolution_y=636;scene.render.resolution_percentage=100
cam.location.y=45.
scene.render.filepath=str(dest/'05 Taper comparison.png')
bpy.ops.render.render(write_still=True)
