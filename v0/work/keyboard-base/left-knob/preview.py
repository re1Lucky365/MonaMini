import bpy
from pathlib import Path
from mathutils import Vector
import math, sys
p=Path(sys.argv[sys.argv.index('--')+1]).resolve()
model=p/'work/keyboard-base/checks/left-knob-inset-floor/render'
output=p/'outputs/Mona 3.5-inch retro case/Left knob - inset screw-on floor'
boardkit=output
integrated='--integrated' in sys.argv
retro=integrated or '--tall-crt' in sys.argv
rise=26.0 if retro else 0.
if retro:
    model=p/'work/keyboard-base/checks/tall-crt/render'
    output=output.parent/('Mona - integrated CRT keyboard' if integrated else 'Tall CRT - lift-off Pi housing')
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
item(p/'work/keyboard-base/checks/left-knob-inset-floor/floor-assembled.stl',shadow)

a=math.radians(15)
def deck(x,y,z): return (x,y*math.cos(a)-z*math.sin(a),23+y*math.sin(a)+z*math.cos(a))
base_mesh='integrated-crt/keyboard-assembled.stl' if integrated else 'left-knob-inset-floor/shell-assembled.stl'
base=item(p/'work/keyboard-base/checks'/base_mesh,ivory)
for file, material_, z, x, height in [('04 Spring-grip D knob.stl',blush,1.65,-56.65,17.4)]:
    obj=item(boardkit/file,material_)
    for v in obj.data.vertices:
        vx,vy,vz=v.co
        v.co=(vx,-vy,height-vz)
    obj.data.update()
    obj.rotation_euler.x=a; obj.location=deck(x,26.525,z)
legendfont=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
for i in range(8):
    x=-9.5+(-33,-11,11,33)[i%4]; y=(17,36.05)[i//4]
    shift=(15.,11.)[i//4]; x+=shift
    cap=item(keys/f'key-{i+1}.stl',blush)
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
head_objects=[]
for name,finish in [('pod',ivory),('lid',ivory),('rear',ivory),('trim',ivory),('ring' if retro else 'pink-ring',blush),('badge' if retro else 'orange-badge',peel)]:
    head_objects.append(item(model/(name+'.stl'),finish))
if retro:
    if not integrated:
        dock=item(model/'dock.stl',ivory)
    latch=item(model/'lock.stl',peel)
a=math.radians(82)
for name in ('glass','pixels'):
    display_mesh=p/'work/keyboard-base/checks/integrated-crt' if integrated else keys
    ob=item(display_mesh/(name+'.stl'),glassmat)
    ob.location.y+=rise*math.cos(a)
    ob.location.z+=rise*math.sin(a)
    head_objects.append(ob)
a=math.radians(82)
def panel(x,y,z):
    return (x,59+(y+rise)*math.cos(a)-z*math.sin(a),79+(y+rise)*math.sin(a)+z*math.cos(a))
# Socket proxies are installed in assembly coordinates, behind the actual printed holes.
metal=material('Port shields',(.46,.49,.50),.29)
inside=material('USB and RJ45 liner',(.024,.027,.026))
def portbox(bounds,m):
    x0,x1,y0,y1,z0,z1=bounds
    bpy.ops.mesh.primitive_cube_add(size=1,location=panel((x0+x1)/2,(y0+y1)/2,(z0+z1)/2))
    ob=bpy.context.object;ob.dimensions=(x1-x0,y1-y0,z1-z0)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.rotation_euler[0]=a;ob.data.materials.append(m);head_objects.append(ob)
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
head_objects.append(lcd)
cam.location=(-151,-279,178);aim(cam,(-9.5,60,63));cd.ortho_scale=229
scene.render.resolution_x=1000;scene.render.resolution_y=800
if retro:
    cam.location=(-151,-305,176)
    aim(cam,(-9.5,60,75));cd.ortho_scale=243
scene.render.filepath=str(output/('Assembled.jpg' if integrated else 'Tall CRT assembled.png' if retro else 'Mona - left knob.png'))
if integrated:
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=94
bpy.ops.render.render(write_still=True)
if integrated:
    for obj in head_objects+[latch]:
        obj.hide_render=True
    cam.location=(104,-185,254)
    aim(cam,(-10,57,24));cd.ortho_scale=190
    scene.render.filepath=str(output/'Keyboard and cradle.jpg')
    bpy.ops.render.render(write_still=True)
elif retro:
    # Show the two dock tongues and the matching lock pulled toward the user's right.
    for obj in head_objects:
        obj.location.y += 35*math.cos(a)
        obj.location.z += 35*math.sin(a)
    latch.location.x+=69
    cam.location=(179,-253,183)
    aim(cam,(-3,60,92));cd.ortho_scale=266
    scene.render.filepath=str(output/'Lift-off dock.png')
    bpy.ops.render.render(write_still=True)
