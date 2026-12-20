from assembly import *
for n,thing in zip('body previousback spk carrier glass usb usb_harness cable elbow plug board keys foot pin'.split(),(body,panel,speakers[0],carrier,glass,keyboard_elbow,keyboard_rise,cable(2.4),elbow,plug,pcb,mount.inverse()*keyboard,shoe*Pos(0,-26,0)*box(-67,32,-35.8,-27,-39,-5),shoe*Pos(0,-26,0)*lock)):
 b=thing.bounding_box()
 print(n,'local centered range',tuple(round(x,2) for x in b.min-Vector(X,Y,0)),tuple(round(x,2) for x in b.max-Vector(X,Y,0)))
for z in (-34,-45,-55,-65,-70,-75,-77,-80):
 cut=cable(2.4).intersect(Plane.XY.offset(z))
 print(z,[(tuple(round(x,2) for x in v.bounding_box().min-Vector(X,Y,0)),tuple(round(x,2) for x in v.bounding_box().max-Vector(X,Y,0))) for v in cut])
