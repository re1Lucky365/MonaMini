import bpy,time
s=bpy.context.scene
s.render.engine='BLENDER_WORKBENCH'
s.render.resolution_x=840
s.render.resolution_y=540
s.render.resolution_percentage=100
s.display.render_aa='8'
s.render.filepath='/tmp/mona-motion-render-probe.png'
t=time.monotonic()
bpy.ops.render.render(write_still=True)
print('RENDER_SECONDS',time.monotonic()-t)
