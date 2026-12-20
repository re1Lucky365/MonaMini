import bpy
from pathlib import Path
from mathutils import Vector
import math, sys
p=Path(sys.argv[sys.argv.index('--')+1]).resolve()
model=p/'work/keyboard-base/checks/left-knob-inset-floor/render'
output=p/'outputs/Mona 3.5-inch retro case/Left knob - inset screw-on floor'
boardkit=output
integrated=True
tmp=Path(sys.argv[-1])
new=tmp/'render'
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
blush=material('Blush',(.95,.278,.405))
peel=material('Tangerine',(1.,.198,.024))
dark=material('Switch bases',(.22,.23,.19))
ink=material('Dark green lettering',(.074,.11,.08))
item(new/'Inset.stl',shadow)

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
    j=(i+4)%8+1
    cap=item(next(new.glob(f'{j:02d} *.stl')),blush)
    cap.location=deck(x,y,4.78);cap.rotation_euler.x=a
    bpy.ops.mesh.primitive_cube_add(size=1,location=deck(x,y,1.3))
    body=bpy.context.object;body.dimensions=(15.55,15.55,2.5)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);body.rotation_euler[0]=a
    body.data.materials.append(dark)
bpy.ops.mesh.primitive_plane_add(size=15000,location=(0,0,-.05))
back=material('Backdrop',(.68,.55,.48))
bsh=back.node_tree.nodes['Principled BSDF']
bsh.inputs['Emission Color'].default_value=(.76,.58,.50,1)
bsh.inputs['Emission Strength'].default_value=.18
bpy.context.object.data.materials.append(back)
def aim(o,pt):o.rotation_euler=(Vector(pt)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,loc,watts,size):
    lamp=bpy.data.lights.new(name,'AREA');lamp.energy=watts;lamp.shape='DISK';lamp.size=size
    ob=bpy.data.objects.new(name,lamp);scene.collection.objects.link(ob);ob.location=loc;aim(ob,(-10,56,15))
lamp('Window',(-180,-160,230),670000,180);lamp('Fill',(160,-65,140),320000,140);lamp('Rim',(40,195,180),560000,130)
cd=bpy.data.cameras.new('Product view');cd.type='ORTHO';cd.ortho_scale=216;cd.clip_end=14000
cam=bpy.data.objects.new('Product view',cd);scene.collection.objects.link(cam);cam.location=(-147,-207,183);aim(cam,(-9.5,57,15));scene.camera=cam
scene.world.color=(.32,.32,.32)
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=960;scene.render.resolution_y=620;scene.render.resolution_percentage=100
scene.render.filepath=str(output/'Keyboard base preview.png')

rim=material('Warm black elastomer',(.046,.052,.049))
glassmat=material('Glass perimeter',(.013,.025,.024),.23)
head_objects=[]
for name,finish in [('Shell',ivory),('Ring',blush),('Badge',peel)]:
    head_objects.append(item(new/(name+'.stl'),finish))
if retro:
    if not integrated:
        dock=item(model/'dock.stl',ivory)
    latch=item(model/'lock.stl',peel)
a=math.radians(82)
for name in ('glass','pixels'):
    display_mesh=p/'work/keyboard-base/checks/integrated-crt' if integrated else keys
    ob=item(display_mesh/(name+'.stl'),glassmat)
    ob.location.x-=5
    ob.location.y+=(rise+6.4)*math.cos(a)-4*math.sin(a)
    ob.location.z+=(rise+6.4)*math.sin(a)+4*math.cos(a)
    head_objects.append(ob)
a=math.radians(82)
def panel(x,y,z):
    return (x,59+(y+rise)*math.cos(a)-z*math.sin(a),79+(y+rise)*math.sin(a)+z*math.cos(a))
# Socket proxies are installed in assembly coordinates, behind the actual printed holes.
metal=material('Port shields',(.46,.49,.50),.29)
inside=material('USB and RJ45 liner',(.024,.027,.026))
def portbox(bounds,m):
    x0,x1,y0,y1,z0,z1=bounds
    bpy.ops.mesh.primitive_cube_add(size=1,location=panel((x0+x1)/2-5,(y0+y1)/2+6.4,(z0+z1)/2+4))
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
rect=[panel(-9.5+x,6+y,2.95) for x,y in [(-36.72,-24.48),(36.72,-24.48),(36.72,24.48),(-36.72,24.48)]]
me=bpy.data.meshes.new('480 by 320 screen');me.from_pydata(rect,[],[(0,1,2,3)]);me.update()
lcd=bpy.data.objects.new('Pink flower on Mona',me);scene.collection.objects.link(lcd)
uv=me.uv_layers.new()
for i,v in zip(me.polygons[0].loop_indices,[(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=v
img=material('Live flower',(.12,.13,.12)); node=img.node_tree.nodes.new('ShaderNodeTexImage')
node.image=bpy.data.images.load(str(p/'work/mona-case/amp-revision/flower.png'))
sh=img.node_tree.nodes.get('Principled BSDF')
img.node_tree.links.new(node.outputs['Color'],sh.inputs['Emission Color'])
img.node_tree.links.new(node.outputs['Color'],sh.inputs['Base Color']);sh.inputs['Emission Strength'].default_value=.52
me.materials.append(img)
head_objects.append(lcd)
output=p/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong/Preview'
graphite=material('Graphite',(.019,.023,.029),.4)
hardware=material('Socket cap screws',(.34,.35,.36),.29)
hardware.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.70
rear=item(new/'Panel.stl',ivory)
rails=[item(new/(nm+'.stl'),ivory) for nm in ['Left','Right']]
rearfix=item(new/'Rear.stl',hardware)
item(new/'Mic.stl',graphite)
carrier=item(new/'Dual.stl',ivory)
pair=[item(new/f'box{j}.stl',graphite) for j in [0,1]]
m4=item(new/'M4.stl',hardware)
stud=item(new/'M2.5.stl',hardware)
item(new/'board.stl',green)
for j in [0,1]: item(new/f'amp{j}.stl',material('Amp'+str(j),(.21,.082,.28)))
scene.render.resolution_x=1240;scene.render.resolution_y=1040
scene.render.image_settings.file_format='PNG'
scene.cycles.samples=6
if '--metal' in sys.argv:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='METAL'
    for dev in prefs.get_devices_for_type('METAL'): dev.use=dev.type=='METAL'
    scene.cycles.device='GPU'
    scene.render.use_persistent_data=True
scene.render.image_settings.color_mode='RGB'
scene.world.color=(.40,.37,.35)
lamp('Rear softbox',(-155,307,244),540000,184)
scene.view_settings.exposure=-.025
def view(name,position,target,span):
    cam.location=position;aim(cam,target);cd.ortho_scale=span
    scene.render.filepath=str(output/(name+'.png'))
    bpy.ops.render.render(write_still=True)
view('01 Mona',(207,-293,206),(-9.5,72,82),275)
view('07 Taper',(302,-38,236),(-9.5,77,83),275)
view('00 Centred',(-9.5,70-410*math.sin(a),81+410*math.cos(a)),(-9.5,70,82),227)
view('02 Left ports',(-285,-230,208),(-9.5,72,80),272)
rear.hide_render=True
rearfix.hide_render=True
view('03 Inside',(-104,465,172),(-10,85,80),243)
for obj in [*pair,*rails,m4]:
    obj.location+=Vector((0,math.sin(a),-math.cos(a)))*59
view('04 Rails',(197,488,254),(-10,110,81),290)
# A free-standing view of the M4 test with the box above its posts.
for obj in scene.objects:
    if obj.type in ('MESH','FONT') and obj.name!='Plane':obj.hide_render=True
test=item(next((output.parent/'Print').glob('01 *.stl')),ivory)
test.rotation_euler.z=math.pi/2
box=item(new/'box0.stl',graphite)
from mathutils import Matrix
inv=(Matrix.Translation(Vector((0.,59.,79.))) @ Matrix.Rotation(math.radians(82),4,'X') @ Matrix.Translation(Vector((-61.75,32.,-57.95))) @ Matrix.Rotation(math.radians(90),4,'Y')).inverted()
box.matrix_world=Matrix.Translation((0,0,27)) @ Matrix.Rotation(math.radians(90),4,'Z') @ inv
pink=material('Guides',(.80,.16,.21))
for xx in [-45,45]:
    for yy in [-18,18]:
        for i in range(7):
            bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.30,depth=1.95,location=(xx,yy,17.65+3.7*i))
            bpy.context.object.data.materials.append(pink)
view('05 Frame',(-130,-257,219),(0,0,25),140)
