"""Same-scale orthographic comparison of the two physical shells."""
from pathlib import Path
import sys
from mathutils import Matrix
src=(Path(__file__).parent/'render.py').read_text()
exec(src[:src.index("view('01 Classic Slim Mona'")])
# Isolate the screen module and bring the face perpendicular to the camera.
scene=bpy.context.scene
for o in list(scene.objects):
    o.hide_render=True
def place(ob,x):
    ob.hide_render=False
    ob.matrix_world=(Matrix.Translation((x,0,0)) @ Matrix.Rotation(-a,4,'X')
                     @ Matrix.Translation((9.5,-coords['y'],-coords['z']))) @ ob.matrix_world
def twin(ob):
    d=ob.copy()
    scene.collection.objects.link(d)
    return d
old=item(tmp.parent.parent/'bloom-classic'/'qa/render/Shell.stl',ivory)
place(old,-79)
place(head_objects[0],79)
old_ring=item(tmp.parent.parent/'bloom-classic'/'qa/render/Ring.stl',blush)
place(old_ring,-79)
place(head_objects[1],79)
for ob in [head_objects[2],head_objects[3],lcd,rear,carrier,board,*pair]:
    place(twin(ob),-79)
    place(ob,79)
cam.hide_render=False
cam.location=(0,1,380)
cam.rotation_euler=(0,0,0)
cd.ortho_scale=332
scene.world.color=(.093,.073,.064)
def key(x,y,z,power,sz):
    bpy.ops.object.light_add(type='AREA',location=(x,y,z))
    ob=bpy.context.object
    ob.data.energy=power
    ob.data.size=sz
    aim(ob,(0,1,0))
key(-24,201,270,1230000,275)
key(10,-110,188,610000,240)
key(0,56,-185,290000,188)
typeface=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
def label(x,y,text,sz,rgb):
    d=bpy.data.curves.new(text,'FONT')
    d.font=typeface; d.body=text; d.align_x='CENTER'; d.align_y='CENTER'; d.size=sz
    ob=bpy.data.objects.new('Label',d);scene.collection.objects.link(ob);ob.location=(x,y,30)
    mat=bpy.data.materials.new(text);mat.use_nodes=True
    e=mat.node_tree.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*rgb,1)
    mat.node_tree.links.new(e.outputs[0],mat.node_tree.nodes.get('Material Output').inputs['Surface'])
    ob.data.materials.append(mat)
for x,title,sub in [(-79,'BEFORE','108.1 mm pink frame'),(79,'AFTER','96.7 mm pink frame')]:
    label(x,85,title,6.8,(1.18,.93,.85) if x<0 else (1.7,.56,.73))
    label(x,76,sub,8.7,(1.28,1.14,1.08))
scene.render.resolution_x=1660;scene.render.resolution_y=940
scene.cycles.samples=8
scene.render.filepath=str(output/'08 Before and after.png')
bpy.ops.render.render(write_still=True)
