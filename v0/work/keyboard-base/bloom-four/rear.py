"""Inspect the four corner fasteners and restored roof from the back."""
from pathlib import Path
src=(Path(__file__).parent/'render.py').read_text()
exec(src[:src.index("view('01 Classic Four Mona'")])
wire.hide_render=True
lamp('Back fill',(-30,310,110),380000,185)
scene.render.resolution_x=1140
scene.render.resolution_y=990
view('09 Rear panel',(-163,445,200),(-9.5,91,83),245)
