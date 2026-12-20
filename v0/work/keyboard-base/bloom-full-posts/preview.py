from pathlib import Path
exec(Path(__file__).with_name('carrier_view.py').read_text())
for ob in list(scene.objects):
    if ob.type in ['MESH','FONT'] and ob.name!='Plane':ob.hide_render=True
piece=item(next((output.parent/'Print').glob('*posts B.stl')),ivory)
scene.render.resolution_x=1140
scene.render.resolution_y=795
scene.cycles.samples=12
scene.view_settings.exposure=-.23
view('Full posts',(-63,-162,124),(0,0,3.7),146)
view('Post detail',(-55,-87,50),(-18.5,-24.1,6),25)
