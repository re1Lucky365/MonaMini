from build import *
shell=import_brep(tmp/'data/body.brep')
clip=box(6.5,65,24.2,69,-28.32,9.)
corner=shell&clip
print('cut',len(corner.solids()),corner.is_valid,flush=True)
# 0.35 mm clearance against the 46.5 mm top edge of the carrier.
stop=box(13.,40.,46.85,49.25,-32.,-28.05)
corner=corner.fuse(stop).clean()
save('power_coupon',corner,'00 Right power - corner test',Rot(X=180))
