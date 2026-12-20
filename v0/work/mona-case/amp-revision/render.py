import bpy, math, sys
from pathlib import Path
from mathutils import Vector
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
scene.render.resolution_x=1100
scene.render.resolution_y=850
scene.view_settings.view_transform='AgX'
scene.world=bpy.data.worlds.new('Studio')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.72,.76,.81,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.40

def mat(name,color,rough=.46,metal=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    return m
ivory=mat('ivory',(.79,.675,.51)); sage=mat('olive',(.235,.345,.25))
ochre=mat('terracotta',(.65,.19,.075)); glass=mat('glass edge',(.014,.021,.022),.24)
base=mat('base',(.26,.26,.225)); cream=mat('keycaps',(.86,.78,.61))
objects={}
for f in (root/'production'/'display-model').glob('*.stl'):
    n=f.stem
    if n=='pixels': continue
    m=(cream if n.startswith('key-') else sage)
    if n=='key-8': m=sage
    if n=='key-4': m=ochre
    if n=='monitor-shell' or n=='keyboard-shell' or n=='pi-carrier': m=ivory
    if n=='screen-trim': m=glass
    if n.startswith('skid-'): m=base
    if n=='glass': m=glass
    if n=='base-cover': m=base
    bpy.ops.wm.stl_import(filepath=str(f))
    ob=bpy.context.object; ob.name=n; ob.data.materials.append(m); objects[n]=ob
    # Preserve planar details while smoothing tessellated fillets.
    bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object,'shade_auto_smooth') and False else None
angle=math.radians(82)
def screen_point(x,y,z):
    return (x,59+y*math.cos(angle)-z*math.sin(angle),79+y*math.sin(angle)+z*math.cos(angle))
panel_pts=[screen_point(-4.5+x,-.4+y,-1.04) for x,y in [(-36.72,-24.48),(36.72,-24.48),(36.72,24.48),(-36.72,24.48)]]
me=bpy.data.meshes.new('LCD'); me.from_pydata(panel_pts,[],[(0,1,2,3)]); me.update()
screen=bpy.data.objects.new('LCD',me); scene.collection.objects.link(screen)
uv=me.uv_layers.new()
for li,coord in zip(me.polygons[0].loop_indices,[(0,0),(1,0),(1,1),(0,1)]): uv.data[li].uv=coord
lcd=mat('lit LCD',(.06,.07,.11),.32); p=lcd.node_tree.nodes.get('Principled BSDF')
tex=lcd.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(str(root/'flower.png'))
lcd.node_tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])
lcd.node_tree.links.new(tex.outputs['Color'],p.inputs['Emission Color'])
p.inputs['Emission Strength'].default_value=.36; me.materials.append(lcd)
# Suggested legends for eight 1U keycap proxies.
def ink(text,pt,rot):
    curve=bpy.data.curves.new('Legend','FONT');curve.body=text;curve.size=3.8 if len(text)>1 else 5.7
    curve.font=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Bold.ttf',check_existing=True);curve.align_x='CENTER';curve.align_y='CENTER'
    ob=bpy.data.objects.new(text,curve);scene.collection.objects.link(ob);ob.location=pt;ob.rotation_euler=(rot,0,0)
    ob.data.materials.append(glass)
a=math.radians(15)
legends=('←','↓','→','SEND','BACK','↑','UNDO','TALK')
for i in range(8):
    x=-9.5+(-33,-11,11,33)[i%4]; y=(17,36.05)[i//4]; z=10.54
    ink(legends[i],(x,y*math.cos(a)-z*math.sin(a),23+y*math.sin(a)+z*math.cos(a)),a)
bpy.ops.mesh.primitive_plane_add(size=10000,location=(0,0,-36.2)); bpy.context.object.data.materials.append(mat('background',(.53,.57,.545)))
def aim(o,pt): o.rotation_euler=(Vector(pt)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,location,power,size):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=location;aim(o,(0,48,52))
area('key',(-150,-160,250),850000,180)
area('fill',(170,-65,165),360000,150)
area('rim',(40,220,215),640000,125)
camdata=bpy.data.cameras.new('Camera');camdata.type='ORTHO';camdata.clip_end=3000;camdata.ortho_scale=216
cam=bpy.data.objects.new('Camera',camdata);scene.collection.objects.link(cam);scene.camera=cam
def plug(name, bounds, frame, material, radius=1):
    x0,x1,y0,y1,z0,z1=bounds
    mid=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)
    loc=screen_point(*mid) if frame else mid
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    ob=bpy.context.object; ob.name=name
    ob.dimensions=(x1-x0,y1-y0,z1-z0)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if frame: ob.rotation_euler.x=angle
    bevel=ob.modifiers.new('moulded edges','BEVEL');bevel.width=radius;bevel.segments=4
    ob.data.materials.append(material)
def lead(name,pts):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.resolution_u=22;data.bevel_depth=1.75;data.bevel_resolution=4
    spline=data.splines.new('BEZIER');spline.bezier_points.add(len(pts)-1)
    for bp,p in zip(spline.bezier_points,pts):
        bp.co=p;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.data.materials.append(cable)
def render(name,eye,target,scale):
    camdata.ortho_scale=scale;cam.location=eye;aim(cam,target)
    scene.render.filepath=str(root/('eight-'+name+'.png'));bpy.ops.render.render(write_still=True)


# Exploded service view. Passive speaker boxes face down into the grilles.
for ob in list(bpy.context.scene.objects):
    if ob.name in ('screen-trim','monitor-shell','keyboard-shell','glass','LCD') or ob.name.startswith('key-') or ob.type=='FONT':
        ob.hide_render=True
objects['pi-carrier'].location.z+=37
objects['base-cover'].location.z+=20
pcb=mat('board green',(.056,.28,.17)); blue=mat('amp blue',(.035,.15,.25))
metal=mat('shield',(.45,.48,.46),.38,.75); dark=mat('hardware',(.032,.038,.037)); wire=mat('wires',(.76,.38,.10))
def part(name,bounds,local,material,dz,rad=1):
    plug(name,bounds,local,material,rad); ob=bpy.context.object; ob.location.z+=dz; return ob
def pipe(name,pts,material,diam):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.resolution_u=10;data.bevel_depth=diam/2;data.bevel_resolution=3
    c=data.splines.new('POLY');c.points.add(len(pts)-1)
    for q,pt in zip(c.points,pts): q.co=(*pt,1)
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.data.materials.append(material)
part('Pi 5 board',(-46.5,38.5,-28,28,-25.2,-23.6),True,pcb,37,.5)
for yc in (-19,-1.1):
    part('USB bank',(-49.5,-32,yc-7.2,yc+7.2,-23.6,-8.5),True,metal,37,.5)
part('mic plug',(-54,-49,-7.5,5.5,-19.1,-13.7),True,metal,37,.4)
part('USB mic',(-63,-53.5,-10,8,-20,-13),True,dark,37,2)
for j in range(4):
    pp=screen_point(-56+j*1.6,-1.1,-12.9)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=.45,location=(pp[0],pp[1],pp[2]+37));bpy.context.object.data.materials.append(metal)
part('Pico',(-47,4,46.5,67.5,8.5,9.5),False,pcb,20,.5)
part('Pico USB',(-48.3,-42,53,61,9.5,12.5),False,metal,20,.5)
part('Pico MCU',(-25,-19,53,59,9.5,10.5),False,dark,20,.3)
for x in (-13., 13.):
    part('MAX98357A board',(x-9.7,x+9.7,78.1,95.9,5.8,7.4),False,blue,20,.4)
    part('speaker terminal',(x-4.1,x+4.1,78.3,84.3,7.4,13.4),False,pcb,20,.45)
    part('MAX98357A',(x-1.8,x+1.8,85.5,89.1,7.4,8.5),False,dark,20,.2)
for i,y in enumerate((31,85)):
    part('speaker box '+str(i),( -59.5,40.5,y-22.5,y+22.5,-25.6,-4.6),False,dark,0,2.0)
    for xx in (-44,25):
        part('strap',(xx-1.5,xx+1.5,y-22.6,y+22.6,-4.6,-3.8),False,base,0,.35)
    pipe('speaker pair',[(40,y+6,-16),(47,y+5,-13),(13,68,0),(11,68,24),((-13.,13.)[i],81,31)],wire,1.3)
def wp(x,y,n,z): a=screen_point(x,y,n);return(a[0],a[1],a[2]+z)
for off,col in ((-1.8,ochre),(0,dark),(1.8,wire)):
    pipe('Pico harness',[wp(30+off,-18,-27,37),wp(31+off,-28,-30,37),wp(-54+off,-31,-24,37),wp(-54+off,-48,-19,21),(-46+off,65,31)],col,1.15)
render('service',(-158,-244,215),(-4,56,64),289)
import json
from bpy_extras.object_utils import world_to_camera_view
pts=[wp(-61,-1,-14,37),(-30,58,30),(13,86,30),(6,33,-3),(6,85,-3)]
marks=[]
for pt in pts:
    q=world_to_camera_view(scene,cam,Vector(pt));marks.append((q.x*scene.render.resolution_x,(1-q.y)*scene.render.resolution_y))
(root/'markers.json').write_text(json.dumps(marks))
