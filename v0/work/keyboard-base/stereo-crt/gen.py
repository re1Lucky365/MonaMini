from pathlib import Path
p=Path('../left-knob/preview.py').read_text().split("cam.location=(-151,-279,178)")[0]
p=p.replace("integrated='--integrated' in sys.argv","integrated=True\ntmp=Path(sys.argv[-1])\nnew=tmp/'render'")
p=p.replace("item(p/'work/keyboard-base/checks/left-knob-inset-floor/floor-assembled.stl',shadow)","item(new/'Inset.stl',shadow)")
p=p.replace("cap=item(keys/f'key-{i+1}.stl',blush)\n    cap.location.x+=shift","j=(i+4)%8+1\n    cap=item(next(new.glob(f'{j:02d} *.stl')),blush)\n    cap.location=deck(x,y,4.78);cap.rotation_euler.x=a")
p=p[:p.index("    face=bpy.data.curves.new")]+p[p.index("bpy.ops.mesh.primitive_plane_add"):]
p=p.replace("('lid',ivory),('rear',ivory),","").replace("work/mona-case/flower.png","work/mona-case/amp-revision/flower.png")
p=p.replace("(.68,.61,.56)","(.37,.335,.325)").replace("(.91,.46,.55)","(.93,.37,.50)")
Path('render.py').write_text(p)
