"""Top orthographic CAD view, one millimetre per ten pixels."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector,Matrix
q=Path(sys.argv[-1]);root=Path(__file__).resolve().parents[3] if '__file__' in globals() else Path.cwd().parents[2]
dest=root/'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Balanced/Preview'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
pose=json.loads((q/'render/pose.json').read_text())
a=-math.radians(pose['angle'])
for n,c in [('Shell',(.88,.75,.57)),('Ring',(.94,.27,.4)),('Panel',(.83,.70,.56)),('box0',(.015,.023,.027)),('box1',(.015,.023,.027))]:
    bpy.ops.wm.stl_import(filepath=str(q/'render'/(n+'.stl')))
    ob=bpy.context.object
    ob.data.transform(Matrix.Rotation(math.pi/2+a,4,'X')@Matrix.Translation((8.70,-pose['y'],-pose['z'])))
    mat=bpy.data.materials.new(n);mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*c,1);ob.data.materials.append(mat)
cd=bpy.data.cameras.new('Orthographic');cd.type='ORTHO';cd.ortho_scale=161
cam=bpy.data.objects.new('Top',cd);scene.collection.objects.link(cam);cam.location=(0,37.65,400)
scene.camera=cam
for x,y,z,w in [(-90,170,180,610000),(130,-55,120,330000)]:
    bpy.ops.object.light_add(type='AREA',location=(x,y,z));ob=bpy.context.object
    ob.data.energy=w;ob.data.size=140;ob.rotation_euler=(Vector((0,37,0))-ob.location).to_track_quat('-Z','Y').to_euler()
scene.world.color=(.27,.22,.2)
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.render.resolution_x=1127;scene.render.resolution_y=840;scene.render.resolution_percentage=100
scene.render.filepath=str(dest/'04 Top view.png')
bpy.ops.render.render(write_still=True)
