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
output=p/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Prewired speakers/Preview'
graphite=material('Graphite',(.019,.023,.029),.4)
hardware=material('Socket cap screws',(.34,.35,.36),.29)
hardware.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.70
rear=item(new/'Panel.stl',ivory)
rails=[item(new/(nm+'.stl'),ivory) for nm in ['Left','Right']]
rearfix=item(new/'Rear.stl',hardware)
adapter=item(new/'Elbow.stl',graphite)
plug=item(new/'PowerPlug.stl',light)
wire=item(new/'PowerLine.stl',light)
carrier=item(new/'Carrier.stl',ivory)
pair=[item(new/f'box{j}.stl',graphite) for j in [0,1]]
m4=item(new/'M4.stl',hardware)
stud=item(new/'M2.5.stl',hardware)
item(new/'board.stl',green)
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

scene.render.resolution_x=1190
scene.render.resolution_y=900
from mathutils import Matrix
def localview(name,position,target,span):
    cp=Vector(panel(*position)); ct=Vector(panel(*target))
    z=(cp-ct).normalized()
    up=Vector(panel(0,0,1))-Vector(panel(0,0,0))
    x=up.cross(z).normalized()
    y=z.cross(x)
    cam.matrix_world=Matrix.Translation(cp) @ Matrix((x,y,z)).transposed().to_4x4()
    cd.ortho_scale=span
    scene.render.filepath=str(output/(name+'.png'))
    bpy.ops.render.render(write_still=True)
def trace(name,points,tint,w):
    cv=bpy.data.curves.new(name,'CURVE')
    cv.dimensions='3D';cv.bevel_depth=w;cv.bevel_resolution=4;cv.use_fill_caps=True
    s=cv.splines.new('BEZIER');s.bezier_points.add(len(points)-1)
    for b,pt in zip(s.bezier_points,points):
        b.co=panel(*pt);b.handle_left_type='AUTO';b.handle_right_type='AUTO'
    obj=bpy.data.objects.new(name,cv);scene.collection.objects.link(obj)
    cv.materials.append(tint);return obj
scene.cycles.samples=5
scene.render.resolution_x=1120;scene.render.resolution_y=810
for obj in scene.objects:
    if obj.type=='MESH':obj.hide_render = obj not in head_objects[:3]
scene.world.color=(.16,.115,.10)
lamp('Under',panel(-160,-223,-105),680000,148)
lamp('Under fill',panel(108,-260,-23),440000,154)
localview('01 Open underside',(-5,-340,-132),(-10,-49,-37),168)
stripe=material('Slot illustration',(.95,.155,.01))
stripe.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(.77,.13,.015,1)
stripe.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.5
guide=trace('Feed from rear',[(-29.35,-55,-89),(-29.35,-55,-69),(-31.6,-55,-61),(-39.4,-56,-50.7),(-47.85,-63,-39.4),(-50.15,-64,-32.5),(-50.15,-64,-20.5)],stripe,.88)
wings=trace('Guide tip',[(-53.15,-64,-24.2),(-50.15,-64,-19.6),(-47.15,-64,-24.2)],stripe,.88)
for b in wings.data.splines[0].bezier_points:b.handle_left_type='VECTOR';b.handle_right_type='VECTOR'
localview('02 Feed the leads',(-5,-340,-132),(-10,-49,-37),168)
wings.hide_render=guide.hide_render=True
for obj in scene.objects:
    if obj.type=='MESH':obj.hide_render=False
rear.hide_render=True; rearfix.hide_render=True
for ob in [wire,adapter,plug]:ob.hide_render=True
for obj in [*pair,*rails,m4]:
    obj.location+=Vector((0,math.sin(a),-math.cos(a)))*45
view('03 Slide in frames',(128,501,227),(-10,115,83),287)
