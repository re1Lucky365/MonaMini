"""Check nominal envelopes in the integrated keyboard BReps. Run in the CAD environment."""
from build123d import Box, Pos, Rot, import_brep, Align, Cylinder, export_step, Compound, Color
from layout import ROOT, OUT, PARTS, START_X, REAR, W, H, PADS, X_CUT, Y_CUT

check = ROOT/'work/keyboard-base/checks/integrated-crt'
shell, floor = [import_brep(check/(name+'.brep')) for name in ('keyboard','floor')]
deck = Pos(0,0,23)*Rot(X=15)
def block(x, y, dx, dy, z0, z1):
    return deck * Pos(START_X+x, REAR-y-dy, z0)*Box(dx,dy,z1-z0,align=(Align.MIN,)*3)
def test(name, a, b):
    share=a.intersect(b)
    v=sum(s.volume for s in share.solids()) if share is not None else 0
    if v>.001:raise AssertionError(f'{name} interference {v} mm3')

def post(x,y,z0,z1,r):
    return deck*Pos(START_X+x,REAR-y,z0)*Cylinder(r,z1-z0,align=(Align.CENTER,Align.CENTER,Align.MIN))
def part(model,name,colour):
    model.label=name
    model.color=Color(colour)
    return model

slab=block(0,0,W,H,-6.6,-5)-block(X_CUT,Y_CUT,8,10,-8,-4)
board=slab
holes=[post(x,y,-7,-4,d/2) for ref,pin,net,x,y,od,d in PADS]
board=board.cut(*holes)
assert board.is_valid and len(board.solids())==1
parts=[part(board,'Mona A0 1.6mm FR4','seagreen')]
# 5 mm clearance between underside of main PCB and the back of each mounted module.
models={
'Pico 2':block(26.13,22.0,51,21,-12.6,-11.6),
'Micro USB body allowance':block(3.13,26.0,23,13,-18,-11.65),
'MAX left':block(42.61,.21,17.78,19.05,-16.8,-11.6),
'MAX right':block(64.61,.21,17.78,19.05,-16.8,-11.6),
'Dial PCB':block(-23.55,6.075,20.05,28,-12.8,-11.2),
'Dial body':block(-20.85,16.775,12.4,12.4,-11.2,-4.305),
}
for key,(name,x,y,_) in PARTS.items():
    if not key.startswith('SW'):continue
    # Plate aperture is nominally 14.1 mm. This is an envelope, not a switch drawing.
    can=block(x-7,y-7,14,14,-5,0)
    test(key,can,shell)
    parts.append(part(can,key,'pink' if key!='SW4' else 'coral'))
    for o in models.values():test('switch tails',block(x-6.2,y-6.5,12.4,8.6,-9.5,-6.6),o)
for k,model in models.items():
    for other in parts:test(k+' vs '+other.label,model,other)
    if not k.startswith('Dial'):test(k,model,shell)
    test(k,model,floor)
    parts.append(part(model,k,'lightsteelblue' if not k.startswith('MAX') else 'plum'))
for ref,pin,net,x,y,od,drill in PADS:
    if not ref.startswith('SW'):
        for n,(name,sx,sy,_) in PARTS.items():
            if n.startswith('SW'):test('solder vs MX '+ref,post(x,y,-5,-4,od/2),block(sx-7.8,sy-7.8,15.6,15.6,-5,-4))
for i in range(37):
    test(f'bare board insertion {i}',Pos(0,0,-i)*slab,shell)
    for k,model in models.items():
        if not k.startswith('Dial'):test(f'{k} insertion {i}', Pos(0,0,-i)*model, shell)
test('board-floor',board,floor)
test('board-shell',board,shell)
for obj in (shell,floor):assert obj.is_valid
export_step(Compound(children=[part(shell,'Keyboard shell','cornsilk'),*parts]),OUT/'Mona A0 fit.step')
print('PASS',len(holes),'drill positions. One solid board, 8 switch bodies, pin areas, module and plug envelopes, floor and 37 vertical insertion samples for board and underside envelopes.')
