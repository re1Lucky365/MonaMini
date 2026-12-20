from pathlib import Path
source=Path('work/keyboard-base/left-knob/preview.py').read_text()
exec(source.split("rim=material(")[0])
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import json
qa=model.parent
cd.ortho_scale=156
cam.location=(-36,-66,268)
aim(cam,(-9.5,67,21))
scene.render.resolution_x=960
scene.render.resolution_y=800
scene.render.resolution_percentage=100
scene.cycles.samples=12
bpy.context.view_layer.update()
theta=math.radians(82)
def project(x,y,z):
    world=(x,59+y*math.cos(theta)-z*math.sin(theta),79+y*math.sin(theta)+z*math.cos(theta))
    v=world_to_camera_view(scene,cam,Vector(world))
    return [round(v.x*960,2),round((1-v.y)*800,2)]
marks={'holes':[project(x,-40,z) for x in (-30.,12.) for z in (-13.,-31.)], 'harness':[project(-55.,-40.,-19.)]}
(qa/'mount-points.json').write_text(json.dumps(marks))
scene.render.filepath=str(qa/'mount-base.png')
bpy.ops.render.render(write_still=True)
