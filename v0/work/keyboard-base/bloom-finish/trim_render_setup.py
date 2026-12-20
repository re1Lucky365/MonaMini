from pathlib import Path
s=Path('render.py').read_text().split('target=Vector(panel(-9.5,6,3.))')[0]
s=s.replace("item(new/(name+'.stl'),finish)","item((tmp.parent/'trim/render' if name=='Ring' else new)/(name+'.stl'),finish)")
s=s.replace("panel(-9.5+x,6+y,2.95)","panel(-9.5+1.67+x,6-.72+y,2.95)").replace('36.0,','36.15,').replace('24.0)','24.25)')
s=s.replace('Screen centred/Preview','Screen centred/Edge to edge/Preview')
s += """
scene.render.resolution_x=1024
scene.render.resolution_y=866
target=Vector(panel(-9.5,6,3.0))
view('Close fit - front',target+Vector((0,-400*math.sin(a),400*math.cos(a))),target,157)
scene.render.resolution_y=948
view('Close fit - assembled',(125,-309,233),(-9,82,73),271)
"""
Path("trim_render.py").write_text(s)
