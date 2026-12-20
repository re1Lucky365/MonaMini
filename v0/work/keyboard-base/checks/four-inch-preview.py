import bpy
from pathlib import Path
from mathutils import Vector
import math, sys
p=Path(sys.argv[sys.argv.index('--')+1]).resolve()
model=p/'work/keyboard-base/checks'
keys=p/'work/mona-case/amp-revision/production/display-model'
scene=bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
def material(name,rgb,rough=.47):
    m=bpy.data.materials.new(name); m.use_nodes=True
    sh=m.node_tree.nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=(*rgb,1)
    sh.inputs['Roughness'].default_value=rough
    return m
def item(path,mat):
    bpy.ops.wm.stl_import(filepath=str(path))
    ob=bpy.context.object; ob.data.materials.append(mat)
    return ob
ivory=material('Warm ivory',(.77,.65,.49))
shadow=material('Forest underside',(.105,.16,.12))
green=material('Sage',(.225,.325,.205))
light=material('Oat',(.88,.78,.60))
orange=material('Persimmon',(.67,.20,.09))
dark=material('Switch bases',(.22,.23,.19))
ink=material('Dark green lettering',(.074,.11,.08))
item(model/'shell.stl',ivory); item(model/'floor.stl',shadow)
item(model/'encoder-insert.stl',ivory); item(model/'volume-knob.stl',orange)
a=math.radians(15)
def deck(x,y,z): return (x,y*math.cos(a)-z*math.sin(a),23+y*math.sin(a)+z*math.cos(a))
for i in range(8):
    x=-9.5+(-33,-11,11,33)[i%4]; y=(17,36.05)[i//4]
    cap=item(keys/f'key-{i+1}.stl',light)
    bpy.ops.mesh.primitive_cube_add(size=1,location=deck(x,y,1.3))
    body=bpy.context.object;body.dimensions=(15.55,15.55,2.5)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);body.rotation_euler[0]=a
    body.data.materials.append(dark)
    face=bpy.data.curves.new('Face','FONT');face.body=str((i+4)%8+1)
    face.align_x='CENTER';face.align_y='CENTER';face.size=4.3;face.extrude=.015
    label=bpy.data.objects.new('Cap legend',face);scene.collection.objects.link(label)
    label.rotation_euler[0]=a;label.location=deck(x,y,10.52);label.data.materials.append(ink)
bpy.ops.mesh.primitive_plane_add(size=3000,location=(0,0,-.05))
bpy.context.object.data.materials.append(material('Backdrop',(.47,.505,.45)))
def aim(o,pt):o.rotation_euler=(Vector(pt)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,loc,watts,size):
    lamp=bpy.data.lights.new(name,'AREA');lamp.energy=watts;lamp.shape='DISK';lamp.size=size
    ob=bpy.data.objects.new(name,lamp);scene.collection.objects.link(ob);ob.location=loc;aim(ob,(-10,56,15))
lamp('Window',(-180,-160,230),670000,180);lamp('Fill',(160,-65,140),320000,140);lamp('Rim',(40,195,180),560000,130)
cd=bpy.data.cameras.new('Product view');cd.type='ORTHO';cd.ortho_scale=216;cd.clip_end=1500
cam=bpy.data.objects.new('Product view',cd);scene.collection.objects.link(cam);cam.location=(-147,-207,183);aim(cam,(-9.5,57,15));scene.camera=cam
scene.world.color=(.32,.32,.32)
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=960;scene.render.resolution_y=620;scene.render.resolution_percentage=100
scene.render.filepath=str(p/'outputs/Mona keyboard base/Keyboard base preview.png')
bpy.ops.render.render(write_still=True)
