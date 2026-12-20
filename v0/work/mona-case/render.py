import bpy, math, sys
from pathlib import Path
from mathutils import Vector
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=24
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
ivory=mat('ivory',(.79,.675,.51)); sage=mat('olive',(.205,.295,.20))
ochre=mat('terracotta',(.65,.19,.075)); glass=mat('glass edge',(.014,.021,.022),.24)
base=mat('base',(.26,.26,.225)); cream=mat('keycaps',(.86,.78,.61))
objects={}
for f in (root/'eight-exports'/'display-model').glob('*.stl'):
    n=f.stem
    if n=='pixels': continue
    m=(cream if n.startswith('key-') else ivory)
    if n=='key-8': m=sage
    if n=='key-4': m=ochre
    if n=='screen-trim': m=sage
    if n=='glass': m=glass
    if n=='base-cover': m=base
    bpy.ops.wm.stl_import(filepath=str(f))
    ob=bpy.context.object; ob.name=n; ob.data.materials.append(m); objects[n]=ob
    # Preserve planar details while smoothing tessellated fillets.
    bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object,'shade_auto_smooth') and False else None
angle=math.radians(82)
def screen_point(x,y,z):
    return (x,59+y*math.cos(angle)-z*math.sin(angle),73+y*math.sin(angle)+z*math.cos(angle))
panel_pts=[screen_point(-2+x,y,-1.04) for x,y in [(-37,-24.7),(37,-24.7),(37,24.7),(-37,24.7)]]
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
    x=(-33,-11,11,33)[i%4]; y=(17,36.05)[i//4]; z=10.54
    ink(legends[i],(x,y*math.cos(a)-z*math.sin(a),17+y*math.sin(a)+z*math.cos(a)),a)
bpy.ops.mesh.primitive_plane_add(size=10000,location=(0,0,-.2)); bpy.context.object.data.materials.append(mat('background',(.53,.57,.545)))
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
render('front',(142,-227,150),(0,52,55),216)
cable=mat('ivory cable',(.84,.83,.75),.52);dark=mat('mic',(.046,.055,.055),.58)
metal=mat('connector metal',(.42,.43,.43),.33,.75)
plug('USB-A shell',(-55,-47,-19,-6,-19,-13),True,metal,.4)
plug('USB-A moulding',(-76,-54,-20,-5,-20,-12),True,cable,2)
plug('USB microphone socket',(-54,-47,4,17,-19,-13),True,metal,.4)
plug('Microphone body',(-67,-53,2,19,-20,-12),True,dark,2.8)
plug('Pico plug',(-73,-55.3,66.2,77.8,7.2,15),False,cable,1.7)
lead('External Pico cable',[screen_point(-76,-12.5,-16),screen_point(-88,-12.5,-16),(-95,66,32),(-89,72,11),(-73,72,11)])
plug('Pi power', (22,35,29,55,-26,-17),True,cable,2.1)
lead('Power cable',[screen_point(28.5,54,-21.5),screen_point(28.5,63,-21.5),screen_point(30,74,-25)])
render('connector-side',(-205,-192,166),(-10,56,58),247)
# Project the actual connector proxy positions for an annotated assembly view.
import json
from bpy_extras.object_utils import world_to_camera_view
points=[screen_point(28.5,48,-21.5),screen_point(-63,10,-15),screen_point(-68,-12.5,-16),(-70,72,11)]
markers=[]
for pt in points:
    p=world_to_camera_view(scene,cam,Vector(pt))
    markers.append((p.x*scene.render.resolution_x,(1-p.y)*scene.render.resolution_y))
(root/'port-markers.json').write_text(json.dumps(markers))
