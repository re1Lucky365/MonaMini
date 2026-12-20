# Use the same solids, assembly poses and materials as the print guide.
from pathlib import Path
exec(Path(__file__).with_name('render.py').read_text().split("view('01 Mona'")[0])
import mathutils
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
all_meshes=[]
for obj in list(scene.objects):
    if obj.type!='MESH' or obj.name=='Plane':continue
    all_meshes.append(obj)
    obj.select_set(True)
    obj.data.transform(mathutils.Matrix.Scale(.001,4) @ mathutils.Matrix.Translation((9.5,-78.,0.)) @ obj.matrix_world)
    obj.matrix_world=mathutils.Matrix.Identity(4)
    obj.data.update()
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
bpy.context.view_layer.update()
mins=[min(pt[axis] for obj in all_meshes for pt in obj.bound_box) for axis in range(3)]
maxs=[max(pt[axis] for obj in all_meshes for pt in obj.bound_box) for axis in range(3)]
dims=[(b-a)*1000 for a,b in zip(mins,maxs)]
print('USD physical dimensions in mm',dims,'meshes',len(all_meshes))
assert abs(dims[0]-137)<.01 and 155<dims[1]<157 and 168<dims[2]<172
bpy.ops.wm.usd_export(filepath=str(output/'Mona Bloom - six screws.usdz'),selected_objects_only=True,convert_orientation=True,export_lights=False,export_cameras=False,convert_world_material=False,export_custom_properties=False,root_prim_path='/Mona',export_textures_mode='NEW')
