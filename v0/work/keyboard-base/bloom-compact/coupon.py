"""Exact lower cross-section of the right speaker bay with rear entry and front stop."""
from build import *
body=import_brep(tmp/'data/body.brep')
print('centre',body.bounding_box().center())
cut=body.intersect(rail(1,18.3,62.,-66.,-43.65,-85.,-32.65))
for p in cut.solids():print(round(p.volume,3),p.bounding_box())
piece=max(cut.solids(),key=lambda p:p.volume)
save('trial',piece,'00 Speaker wire slide test')
