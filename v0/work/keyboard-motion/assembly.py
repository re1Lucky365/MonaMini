"""Mona keyboard motion study. Dimensions in mm; switch and cap proxies are illustrative."""
from pathlib import Path
from math import cos, sin, pi, radians
import bpy, bmesh, json
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parents[2]
scratch=root/'work/keyboard-motion'
kit=root/'outputs/Mona 3.5-inch retro case'
output=kit/'Keyboard animation'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def collection(name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c
base_col=collection('01 · Printed shell')
detail_col=collection('02 · Section of the same shell')
staging=collection('03 · Cameras')
def move(o,c):
    for other in list(o.users_collection): other.objects.unlink(o)
    c.objects.link(o)
    return o
def new(name,dat,col):
    o=bpy.data.objects.new(name,dat);col.objects.link(o);return o
def mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1)
    return m
cream=mat('Cream · printed shell',(.89,.761,.580))
pale=mat('Cream · keycaps',(.96,.855,.692))
rose=mat('Blush pink accent',(.95,.45,.55))
orange=mat('Orange accent',(.93,.265,.075))
lower=mat('Switch · off-white base',(.80,.84,.85))
housing=mat('Switch · pale top housing',(.67,.79,.84))
clipmat=mat('Switch · retaining clips',(.35,.56,.64))
blue=mat('Switch · blue MX stem',(.03,.38,.75))
contacts=mat('Switch · metal contacts',(.80,.51,.15))
ink=mat('Key legends',(.15,.116,.13))
resin=mat('Section · cut face',(.92,.58,.37))
def finish(o,name,col,m,parent=None):
    o.name=name;move(o,col);o.data.materials.append(m)
    if parent: o.parent=parent
    return o
def rounded_rect(w,d,r):
    pts=[]
    for cx,cy,a in [(w/2-r,d/2-r,0),(-w/2+r,d/2-r,90),(-w/2+r,-d/2+r,180),(w/2-r,-d/2+r,270)]:
        for j in range(6):
            t=radians(a+90*j/5);pts.append((cx+r*cos(t),cy+r*sin(t)))
    return pts
def mesh(name,verts,faces,col,m,parent=None):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    o=new(name,me,col);o.data.materials.append(m);o.parent=parent
    return o
def stacks(name,layers,col,m,parent=None,cavity=False):
    # Sequential rings around a solid or down the inside of a hollow open-bottom part.
    verts=[]
    for z,w,d,r in layers: verts.extend((x,y,z) for x,y in rounded_rect(w,d,r))
    n=24; faces=[]
    for j in range(len(layers)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    end=(len(layers)-1)*n
    if cavity:
        # The sequence starts on the inside ceiling, descends the inside, then goes up the outside.
        faces.append(tuple(reversed(range(n))))
    else: faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range(end,end+n)))
    return mesh(name,verts,faces,col,m,parent)
def box(name,position,size,col,m,parent=None,bev=0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o=bpy.context.object;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    finish(o,name,col,m,parent);o.location=position
    if bev:
        mod=o.modifiers.new('Soft edges','BEVEL');mod.width=bev;mod.segments=2
    return o
def cylinder(name,position,r,h,col,m,parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=h)
    o=finish(bpy.context.object,name,col,m,parent);o.location=position;return o
def bool_apply(target,tool,op):
    bpy.context.view_layer.objects.active=target
    mod=target.modifiers.new(op,'BOOLEAN');mod.operation=op;mod.solver='EXACT';mod.object=tool
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool,do_unlink=True)
def cross(name,z0,z1,col,material,parent=None,width=4.02,web=1.16):
    a=web/2;b=width/2
    xy=[(-a,-b),(a,-b),(a,-a),(b,-a),(b,a),(a,a),(a,b),(-a,b),(-a,a),(-b,a),(-b,-a),(-a,-a)]
    n=len(xy)
    verts=[(x,y,z) for z in (z0,z1) for x,y in xy]
    faces=[tuple(reversed(range(n))), tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,verts,faces,col,material,parent)
def animate_z(o,positions,x,y):
    for f,z in positions:
        o.location=(x,y,z);o.keyframe_insert(data_path='location',frame=f,group='Travel')
def hide_between(o,start,end,reverse=False):
    for f,hidden in [(1,reverse),(start,not reverse),(end+1,reverse)]:
        o.hide_render=hidden;o.hide_viewport=hidden
        for key in ('hide_render','hide_viewport'):o.keyframe_insert(data_path=key,frame=f)
def cap_visibility(o):
    for f,hidden in [(1,True),(123,False)]:
        o.hide_render=hidden;o.hide_viewport=hidden
        for key in ('hide_render','hide_viewport'):o.keyframe_insert(data_path=key,frame=f)
angle=radians(15)
frame=new('Deck datum · 15 degrees',None,base_col);frame.rotation_euler.x=angle;frame.empty_display_size=2
bpy.ops.wm.stl_import(filepath=str(kit/'Keyboard base/01 Keyboard shell.stl'))
shell=finish(bpy.context.object,'Keyboard shell · exported print STL',base_col,cream,frame)
for v in shell.data.vertices: v.co=(v.co.x,37.18608379-v.co.y,-v.co.z)
shell.data.update()
# Non-destructive to the fabrication mesh: use a separate, bounded half-section for the close-up.
section=shell.copy();section.data=shell.data.copy();section.name='Cutaway at key 5 · actual plate';detail_col.objects.link(section)
tool=box('Section limits',(-33.,2.8,-1.65),(25.4,5.6,3.6),detail_col,resin,frame)
bpy.context.view_layer.update()
bool_apply(section,tool,'INTERSECT')
assert len(section.data.polygons)>10
section.data.materials.append(resin)
for face in section.data.polygons:
    if face.normal.y < -.995: face.material_index=1
hide_between(shell,69,122);hide_between(section,69,122,True)
stems=[];caps=[];housings=[];cap_parts=[];switch_shapes={}
centres=[(x,y) for y in (19.05,0.) for x in (-33.,-11.,11.,33.)]
def make_clip(side, parent, col):
    # Top ledge of the relaxed spring is just below the 1.5 mm plate.
    profile=[(6.68,-.65),(6.89,-.65),(6.96,-1.54),(7.63,-1.54),(7.60,-1.75),(6.89,-3.5),(6.68,-3.60)]
    verts=[(side*x,y,z) for y in (-1.45,1.45) for x,z in profile]
    n=len(profile);faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    faces += [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    o=mesh('Retaining clip',verts,faces,col,clipmat,parent)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
    o.shape_key_add(name='Relaxed');sk=o.shape_key_add(name='Compressed for insertion')
    for i,(v,_,_) in enumerate(verts):
        if abs(v)>7: sk.data[i].co.x=side*6.99
    return o,sk
for i,(x,y) in enumerate(centres):
    n=i+1;c=collection(f'Key {n} · switch and keycap')
    seat=new(f'{n} · housing insertion',None,c);seat.parent=frame;seat.empty_display_size=1.5
    stem=new(f'{n} · moving stem',None,c);stem.parent=seat;stem.empty_display_size=.8
    cap_root=new(f'{n} · cap placement',None,c);cap_root.parent=stem;cap_root.empty_display_size=.7
    stems.append(stem);caps.append(cap_root);housings.append(seat)
    bottom=stacks('Lower switch housing',[(-4.7,12.1,12.5,.45),(-3.8,13.65,13.65,.5),(.05,13.65,13.65,.5)],c,lower,seat)
    collar=stacks('Seating flange',[(0,15.6,15.6,.65),(.3,15.8,15.8,.65),(1.1,15.7,15.7,.7)],c,lower,seat)
    top=stacks('Switch hood',[(1.03,14.7,14.7,1.1),(1.7,14.5,14.2,1.1),(5.5,11.6,10.9,1.2),(5.7,11.3,10.6,1.2)],c,housing,seat)
    cut=box('Stem opening',(0,0,3.5),(6.65,6.65,6.3),c,blue,seat)
    bpy.context.view_layer.update();bool_apply(top,cut,'DIFFERENCE')
    cylinder('Locating post',(0,0,-5.85),1.8,2.7,c,lower,seat)
    pins=[box('Switch contact',(xx,yy,-6.05),(.5,.8,3.8),c,contacts,seat,.12) for xx,yy in ((2.54,5.08),(-3.81,2.54))]
    sliders=[box('Blue slider',(0,0,5.45),(5.6,5.6,2.35),c,blue,stem,.32),cross('MX cross stem',6.5,10.5,c,blue,stem)]
    latch=[]
    for sign in (-1,1):
        o,k=make_clip(sign,seat,c);latch.append(o)
        switch_shapes.setdefault(i,[]).append(k)
    # Same cap family as the case model; this assembly adds a hollow skirt and the actual socket.
    part=stacks('1u keycap',[(12.8,13.2,12.8,1.5),(4.86,16.2,16.2,1.1),(4.78,17.7,17.7,1.55),
                           (5.2,17.95,17.95,1.65),(7.4,17.85,17.85,1.7),(13.6,15.15,14.9,2.0),
                           (14.15,14.5,14.25,2.0)],c,orange if n==4 else rose if n==5 else pale,cap_root,True)
    sleeve=cylinder('Stem socket',(0,0,9.82),2.95,6.55,c,part.data.materials[0],cap_root)
    cut=cross('Cross-shaped socket',6.35,10.7,c,blue,cap_root,width=4.26,web=1.42)
    bpy.context.view_layer.update();bool_apply(sleeve,cut,'DIFFERENCE')
    font=bpy.data.curves.new('Key number','FONT');font.body=str(n);font.align_x='CENTER';font.align_y='CENTER';font.size=4.35
    legend=new(f'{n} · legend',font,c);legend.parent=cap_root;legend.location.z=14.17;font.materials.append(ink)
    cap_parts.append([part,sleeve,legend])
    for ob in cap_parts[-1]:cap_visibility(ob)
    if i!=4:
        for ob in [bottom,collar,top]+pins+sliders+latch+[v for v in c.objects if v.name.startswith('Locating post')]:
            hide_between(ob,69,122)
    if i==4:
        motion=[(1,18),(34,18),(61,7),(78,7),(85,4.1),(90,2.1),(95,.21),(99,0),(360,0)]
        clip_motion=[(1,0),(85,0),(90,1),(97,1),(99,0)]
    else:
        start=16+i*2
        motion=[(1,18),(start,18),(start+17,4.1),(start+21,2.1),(start+26,.21),(start+29,0),(360,0)]
        clip_motion=[(1,0),(start+17,0),(start+21,1),(start+27,1),(start+29,0)]
    animate_z(seat,motion,x,y)
    for k in switch_shapes[i]:
        for f,value in clip_motion:k.value=value;k.keyframe_insert(data_path='value',frame=f)
    start=130+i*2
    animate_z(cap_root,[(1,20),(start,20),(start+22,0),(360,0)],0,0)
    # Plunger and cap move together through the illustrative 4 mm stroke.
    presses=[183+i*15]
    if i in (1,6):presses.append(313)
    if i in (3,4):presses.append(330)
    motion=[(1,0)]
    for f in presses:motion.extend([(f,0),(f+4,-4),(f+8,-4),(f+13,0)])
    motion.append((360,0));animate_z(stem,motion,0,0)
def wp(x,y,z):return Vector((x,y*cos(angle)-z*sin(angle),y*sin(angle)+z*cos(angle)))
def make_cam(label,at,eye,scale):
    cd=bpy.data.cameras.new(label);cd.type='ORTHO';cd.ortho_scale=scale;cd.clip_end=1500
    o=new(label,cd,staging);o.location=wp(*eye)
    o.rotation_euler=(wp(*at)-o.location).to_track_quat('-Z','Y').to_euler()
    return o
wide=make_cam('Camera · assembly',(0,32,2),(-91,-183,142),198)
# In deck coordinates, this is a straight section perpendicular to the switch clip.
macro=make_cam('Camera · flange and clips',(-26.6,0,4.4),(-26.6,-91,6.9),49)
active=make_cam('Camera · key travel',(-.7,14,1.0),(-56,-154,105),125)
for f,cam,name in [(1,wide,'Seat the switches'),(69,macro,'Side section · key 5'),(123,wide,'Fit the keycaps'),(180,active,'Press and release'),(347,wide,'Assembled keyboard')]:
    marker=scene.timeline_markers.new(name,frame=f);marker.camera=cam
scene.frame_start=1;scene.frame_end=360;scene.render.fps=24
scene.render.engine='BLENDER_WORKBENCH';scene.display.render_aa='8'
sh=scene.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.studiolight_rotate_z=radians(22)
sh.studio_light='paint.sl';sh.show_shadows=True;sh.shadow_intensity=.20;sh.show_cavity=True;sh.cavity_type='WORLD'
sh.cavity_ridge_factor=.6;sh.cavity_valley_factor=1.05
sh.background_type='WORLD';scene.world=bpy.data.worlds.new('Pale stone');scene.world.color=(.80,.80,.78)
sh.show_specular_highlight=True;scene.render.film_transparent=False
scene.view_settings.view_transform='Standard'
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001
scene.render.resolution_x=960;scene.render.resolution_y=620;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.image_settings.compression=25
scene.render.filepath='//frames/'
for i in range(8):
    for f,z in [(181,0),(183+i*15+5,-4),(183+i*15+13,0)]:
        scene.frame_set(f)
        assert abs(stems[i].location.z-z)<.001 and abs(housings[i].location.z)<.001
scene.frame_set(109);bpy.context.view_layer.update()
def pixel(x,y,z):
    q=world_to_camera_view(scene,macro,wp(x,y,z))
    return [round(q.x*960),round((1-q.y)*620)]
(scratch/'labels.json').write_text(json.dumps({'Flange':pixel(-33+7.65,-.03,.55),'Clip':pixel(-33+7.52,-1.45,-1.63)}))
scene.frame_set(1);scene.camera=wide
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.overlay.show_overlays=False
bpy.ops.object.select_all(action='DESELECT')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(output/'Mona eight-key assembly.blend'),compress=True)
