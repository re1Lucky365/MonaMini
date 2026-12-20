"""Validate the fit jig relative to the real part, then check the full stack."""
from assembly import *
test=get('test')
for obj in [carrier,*head_screws,keyboard_rise,glass,pcb,elbow]:
    clear('fit fixture',obj,test)
for obj in [body,test]:
    for x,y in fasteners:
        # Full diameter end annulus at the same contact height, clear below
        # the screw head, vertical blind bore down the entire depth.
        tip=cy(x,y,-28.299,-28.0,4.18)-cy(x,y,-28.3,-27.95,1.51)
        assert sum(t.volume for t in tip.cut(obj).solids())<0.001
        clear('shoulder behind',obj,cy(x,y,-29.99,-28.301,4.15))
        clear('blind',obj,cy(x,y,-28.4,-17.61,1.499))
print('Fixture and shell have matching seats and bore depth. Fixture accepts USB, board and carrier.', flush=True)
power_check()
verify()
