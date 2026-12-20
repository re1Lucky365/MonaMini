from pathlib import Path
# Set up one shot with all the parts loaded and reuse the lighting.
exec(Path(__file__).with_name('carrier_view.py').read_text().split('visible([*cover')[0])
scene.cycles.samples=4; scene.render.resolution_x=1000;scene.render.resolution_y=798
visible(cover,False)
view('03 Inside',(-104,465,172),(-10,85,80),251)
shift(speakers,59)
view('04 Rails',(197,488,254),(-10,110,81),292)
shift(speakers,-59)
visible(cover,True)
view('13 Rear',(-134,444,199),(-9.5,95,87),237)
scene.render.resolution_x=1190;scene.render.resolution_y=822
exec('visible([*cover'+Path(__file__).with_name('carrier_view.py').read_text().split('visible([*cover')[1].split('# Free-standing')[0])
