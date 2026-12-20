from pathlib import Path
exec(Path(__file__).with_name('render.py').read_text().split("view('01 Mona'")[0])
scene.render.resolution_x=1060
scene.render.resolution_y=980
scene.cycles.samples=5
view('13 Rear',(-134,444,199),(-9.5,95,87),222)
rear.hide_render=True
rearfix.hide_render=True
view("03 Inside",(-104,465,172),(-10,85,80),243)
for obj in [*pair,*rails,m4]:obj.location+=Vector((0,math.sin(a),-math.cos(a)))*59
view("04 Rails",(197,488,254),(-10,110,81),290)
