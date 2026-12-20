# Views of the fit envelopes. The existing white lead and the optional elbow are alternatives.
from pathlib import Path
exec(Path(__file__).with_name('render.py').read_text().split("view('01 Mona'")[0])
import mathutils
bpy.data.objects['Mic'].hide_render=True
cream=material('Cable jacket',(.96,.95,.92))
black=material('USB microphone',(.022,.023,.028))
def plugbox(name,ct,size,finish,rad):
    bpy.ops.mesh.primitive_cube_add(size=1,location=panel(*ct))
    ob=bpy.context.object;ob.name=name;ob.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);ob.rotation_euler.x=a
    ob.data.materials.append(finish);be=ob.modifiers.new('Rounded moulding','BEVEL');be.width=rad;be.segments=6
    return ob
def cable(path,dia):
    cur=bpy.data.curves.new('cable run','CURVE');cur.dimensions='3D';cur.bevel_depth=dia/2;cur.bevel_resolution=6;cur.use_fill_caps=True
    line=cur.splines.new('BEZIER');line.bezier_points.add(len(path)-1)
    for p,xyz in zip(line.bezier_points,path):
        p.co=panel(*xyz);p.handle_left_type='AUTO';p.handle_right_type='AUTO'
    ob=bpy.data.objects.new('USB cable',cur);scene.collection.objects.link(ob);ob.data.materials.append(cream);return ob
plugbox('Mic plug',(-57.2,5.3,-7.8),(5.5,12,5),metal,.42)
plugbox('Mic capsule',(-63.3,5.3,-8.4),(8,17.6,11.2),black,3.35)
for iy in (-1,0,1):
    for iz in (-1,0,1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.49,depth=.14,location=panel(-67.35,5.3+iy*1.85,-8.4+iz*1.85))
        ob=bpy.context.object;ob.rotation_euler.y=math.pi/2;ob.data.materials.append(material('Mic port',(.002,.002,.002)))
stock=[plugbox('White moulding',(-63.,-12.6,-15.8),(17,13.2,8),cream,1.7),
       plugbox('Sleeve',(-76.9,-12.6,-15.8),(11.5,7.8,6.5),cream,2.6),
       cable([(-79,-12.6,-15.8),(-91,-12.7,-15.8),(-102,-17,-15.8),(-118,-29,-14),(-147,-50,-3),(-220,-56,0)],3.85)]
for i in range(6):
    stock.append(plugbox('Rib',(-73.1-i*1.98,-12.6,-15.8),(1.15,9.6-i*.48,7.5-i*.35),cream,.48))
scene.render.resolution_x=920;scene.render.resolution_y=740;scene.cycles.samples=5
view('08 Straight USB',(-330,-114,183),panel(-57,0,-19),125)
for o in stock:o.hide_render=True
plugbox('Elbow',(-62.,-12.6,-15.8),(15,15.5,10.5),cream,1.9)
cable([(-64.25,-19,-15.8),(-64.25,-24,-15.8),(-60.25,-41,-15.8),(-60.25,-48,-15.8),(-60.25,-82,-15.8)],4)
view('09 Side exit USB',(-330,-114,183),panel(-57,0,-19),125)
# A direct side view of the common slot envelope on the side without a cable.
aimpoint=panel(-9.5,6,-57.95)
scene.render.resolution_x=948;scene.render.resolution_y=960
view('11 Grille',(315,aimpoint[1],aimpoint[2]),aimpoint,123)
