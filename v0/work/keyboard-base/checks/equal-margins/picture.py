import bpy
from pathlib import Path
from mathutils import Vector
import math, sys
p=Path(sys.argv[sys.argv.index('--')+1]).resolve()
model=p/'work/keyboard-base/checks/landscape'
output=Path('/tmp/mona-key-layout')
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
ivory=material('Vanilla cream body',(.87,.73,.54))
shadow=material('Cream floor',(.87,.73,.54))
green=material('Sage',(.225,.325,.205))
light=material('Oat',(.91,.79,.64))
blush=material('Blush',(.91,.46,.55))
peel=material('Tangerine',(.92,.255,.075))
dark=material('Switch bases',(.22,.23,.19))
ink=material('Dark green lettering',(.074,.11,.08))
item(model/'floor.stl',shadow)

a=math.radians(15)
def deck(x,y,z): return (x,y*math.cos(a)-z*math.sin(a),23+y*math.sin(a)+z*math.cos(a))
base=item(p/'work/keyboard-base/checks/equal-margins/shell-assembled.stl',ivory)
boardkit=p/'outputs/Mona 3.5-inch retro case/KY-040 volume control'
for file, material_, z, x, height in [('02 Rotary module plate.stl',ivory,-2.1,39.20000076293945,2.),('03 Orange volume knob.stl',peel,1.65,37.650000762939456,17.4)]:
    obj=item(boardkit/file,material_)
    for v in obj.data.vertices:
        vx,vy,vz=v.co
        v.co=(vx,-vy,height-vz)
    obj.data.update()
    obj.rotation_euler.x=a; obj.location=deck(x,26.525,z)
legendfont=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
for i in range(8):
    x=-9.5+(-33,-11,11,33)[i%4]; y=(17,36.05)[i//4]
    shift=(-11.,-15.)[i//4]; x+=shift
    cap=item(keys/f'key-{i+1}.stl',blush if i==0 else peel if i==7 else light)
    cap.location.x+=shift
    bpy.ops.mesh.primitive_cube_add(size=1,location=deck(x,y,1.3))
    body=bpy.context.object;body.dimensions=(15.55,15.55,2.5)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);body.rotation_euler[0]=a
    body.data.materials.append(dark)
    face=bpy.data.curves.new('Face','FONT');face.body=('←','↓','→','SEND','BACK','↑','UNDO','TALK')[i];face.font=legendfont
    face.align_x='CENTER';face.align_y='CENTER';face.size=(4.35 if len(face.body)==1 else 3.35);face.extrude=.015
    label=bpy.data.objects.new('Cap legend',face);scene.collection.objects.link(label)
    label.rotation_euler[0]=a;label.location=deck(x,y,10.52);label.data.materials.append(ink)
bpy.ops.mesh.primitive_plane_add(size=3000,location=(0,0,-.05))
bpy.context.object.data.materials.append(material('Backdrop',(.68,.61,.56)))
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
scene.render.filepath=str(output/'Keyboard base preview.png')

rim=material('Warm black elastomer',(.046,.052,.049))
glassmat=material('Glass perimeter',(.013,.025,.024),.23)
for name,finish in [('pod',ivory),('lid',ivory),('rear',ivory),('trim',ivory),('pink-ring',blush),('orange-badge',peel)]:
    item(model/(name+'.stl'),finish)
item(keys/'glass.stl',glassmat)
item(keys/'pixels.stl',glassmat)
a=math.radians(82)
def panel(x,y,z):
    return (x,59+y*math.cos(a)-z*math.sin(a),79+y*math.sin(a)+z*math.cos(a))
# Socket proxies are installed in assembly coordinates, behind the actual printed holes.
metal=material('Port shields',(.46,.49,.50),.29)
inside=material('USB and RJ45 liner',(.024,.027,.026))
def portbox(bounds,m):
    x0,x1,y0,y1,z0,z1=bounds
    bpy.ops.mesh.primitive_cube_add(size=1,location=panel((x0+x1)/2,(y0+y1)/2,(z0+z1)/2))
    ob=bpy.context.object;ob.dimensions=(x1-x0,y1-y0,z1-z0)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.rotation_euler[0]=a;ob.data.materials.append(m)
for y in (-19.,-1.1):
    portbox((-49.5,-33.,y-7.05,y+7.05,-23.6,-8.6),metal)
    for z in (-19.8,-12.2):
        portbox((-49.56,-49.49,y-6.3,y+6.3,z-2.55,z+2.55),inside)
        portbox((-49.60,-49.55,y-5.15,y+5.15,z-.9,z+.1),metal)
portbox((-49.5,-31.,10.0,25.6,-23.6,-10.2),metal)
portbox((-49.58,-49.49,11.2,24.4,-22.,-12.),inside)
for x,w in [(27.3,9.1),(12.7,7.3),(-.7,7.3)]:
    portbox((x-w/2,x+w/2,22.,29.2,-23.6,-20.1),metal)
    portbox((x-w/2+.7,x+w/2-.7,29.2,29.24,-23.1,-20.6),inside)
rect=[panel(-4.5+x,-.4+y,-1.05) for x,y in [(-36.72,-24.48),(36.72,-24.48),(36.72,24.48),(-36.72,24.48)]]
me=bpy.data.meshes.new('480 by 320 screen');me.from_pydata(rect,[],[(0,1,2,3)]);me.update()
lcd=bpy.data.objects.new('Pink flower on Mona',me);scene.collection.objects.link(lcd)
uv=me.uv_layers.new()
for i,v in zip(me.polygons[0].loop_indices,[(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=v
img=material('Live flower',(.12,.13,.12)); node=img.node_tree.nodes.new('ShaderNodeTexImage')
node.image=bpy.data.images.load(str(p/'work/mona-case/flower.png'))
sh=img.node_tree.nodes.get('Principled BSDF')
img.node_tree.links.new(node.outputs['Color'],sh.inputs['Emission Color'])
img.node_tree.links.new(node.outputs['Color'],sh.inputs['Base Color']);sh.inputs['Emission Strength'].default_value=.52
me.materials.append(img)
cam.location=(-9.5,-284,186);aim(cam,(-9.5,61,55));cd.ortho_scale=215
scene.render.resolution_x=1000;scene.render.resolution_y=800
scene.render.filepath=str(p/'work/keyboard-base/checks/equal-margins/Mona with KY-040.png');bpy.ops.render.render(write_still=True)
