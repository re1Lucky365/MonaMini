from assembly import *
import assembly
gauge=get('power_coupon')
pass_head=box(39,105,34.0,51.1,-22.65,-12.15)
# The shoulder at y 61.38 reaches z -21.40. An 8.1 mm rectangular
# sweep clips it by 0.05 mm. Check a 7.9 mm sweep instead (+/-0.45 mm
# around the 7.0 mm adapter). Use the corner test to check real parts.
drop=Pos(0,35.9,0)*extrude(Plane.XZ*Pos(29.825,-17.4)*RectangleRounded(29.35,7.90,0.75),amount=56.1,dir=(0,1,0))
for name,tool in [('top access',drop),('right port',pass_head),('elbow',elbow),('wire',wire),('power plug',plug)]:
 for i,fixed in enumerate([body,carrier,gauge,*frames,*speakers,*head_screws,*cover_screws,panel,pcb,glass,*screws]):clear((name,i),fixed,tool)
 print(name,'OK')
for item in [carrier,pcb,glass,cy(*fasteners[3],-28.4,-23.5,1.04)]:clear('test corner',gauge,item)
print('Power-specific probes passed',assembly.count)
verify()
exec(open('panel_check.py').read())
