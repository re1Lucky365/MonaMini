"""Original Tilt B as printed, re-positioned in the local coordinate system."""
from build import *
carrier=import_step(next((out.parent/'CAD').glob("01 Pi*.step")))
print('B raw',carrier.bounding_box(),flush=True)
assert abs(carrier.bounding_box().min.Z+30.70)<.001
c=delta*carrier
export_brep(c,tmp/'data'/'carrier.brep')
for x,y in fasteners:
 assert (c & cy(x,y,-31,-27,1.499)).volume<.0001
print('Reused carrier clears all four shifted screw centres')
