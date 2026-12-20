"""Direct CAD render of the insertion path and carrier. Explode strictly along local Z."""
from pathlib import Path
exec(Path(__file__).with_name('render.py').read_text().split("view('01 Mona'")[0])
scene.render.resolution_x=1210;scene.render.resolution_y=830
scene.cycles.samples=5
def visible(items,state):
    for ob in items:ob.hide_render=not state
def cyl(x,y,z,r,d,mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=d,location=panel(x,y,z))
    ob=bpy.context.object;ob.data.materials.append(mat);ob.rotation_euler.x=a
    return ob
def block(x,y,z,sx,sy,sz,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=panel(x,y,z))
    ob=bpy.context.object;ob.dimensions=(sx,sy,sz);ob.rotation_euler.x=a;ob.data.materials.append(mat);return ob
direction=Vector((0,math.sin(a),-math.cos(a)))
def shift(objects,mm):
    for ob in objects:ob.location+=direction*mm
mic=bpy.data.objects['Mic']
board=bpy.data.objects['board']
spacermat=material('Insulators',(.98,.43,.17))
sleeves=item(new/'Pi.stl',spacermat)
display=head_objects[3:5]+[lcd]
socketset=head_objects[5:-1]
assert board and carrier and len(socketset)>12
pifix=[]
for x in [-28,30]:
    for y in [-18.1,30.9]:
        pifix.append(cyl(x,y,-18.45,2.24,2.3,hardware))
# A simplified schematic of the plug-on display PCB and its header, for orientation.
display+=[block(-9.5,6,.68,85.5,56.5,1.8,material('LCD board',(.035,.13,.24)))]
connection=block(-9.5,-18.10,-9.9,33.02,5.1,19.2,graphite)
stack=[carrier,board,sleeves,*pifix,*socketset,*display,connection]
cover=[rear,rearfix]
speakers=[*rails,*pair,m4]
visible([*cover,*speakers,mic,stud],False)
shift(stack,157)
# Three dashed leaders mark the axial travel from the carrier to the supports.
leads=[]
for x,y in [(-38.5,-29.5),(-55.5,41.),(36.5,41.)]:
    for j in range(9):
        leads.append(cyl(x,y,-90-6.6*j,.6,3.35,peel))
if '--stack-only' not in sys.argv:view('14 Slide carrier',(-420,342,220),(-9.5,157,89),316)
shift(stack,-157)
visible(leads,False)
visible([stud],True)
# Highlight the four actual carrier screws. The six holes at the rim are empty.
stud.data.materials[0]=peel
if '--stack-only' not in sys.argv:view('15 Carrier fasteners',(-9.5,530,67),(-9.5,97,105),200)
stud.data.materials[0]=hardware
visible(head_objects[:2],False)
cut=[item(new/'body_cut.stl',ivory),item(new/'ring_cut.stl',blush)]
if '--stack-only' not in sys.argv:view('16 Cutaway',(-415,36,198),(-11,98,106),222)
visible(cut,False);visible(head_objects[:2],True)
# Free-standing front view, with the Pi and screen moved towards the viewer.
keep=set(stack+[stud])
for ob in list(scene.objects):
    if ob.type not in ['MESH','FONT'] or ob.name=='Plane':continue
    if ob not in keep:ob.hide_render=True
visible([stud,connection],False)
shift([board,*pifix,*socketset],-41)
shift([sleeves],-8)
shift(display,-81)
view('17 Pi stack',(-384,-199,220),(-10,40,116),238)
