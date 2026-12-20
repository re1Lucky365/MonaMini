from assembly import *
import wire_slot
# Swept 8 mm bundle envelope through the open bottom entry to the keyboard.
gauge=wire_slot.cut(4.0,y=-44.,bottom=-97.,entry=False)
clear('rear to keyboard throat',body,gauge)
assert not failures
print('Open 8 mm swept entry, centre at mouth',wire_slot.end)
for key,ref in [('Old shell','body'),('Back','panel'),('Frame','frame')]:
    item=import_brep(base/'bloom-finish/qa/data'/f'{ref}.brep')
    print(key,round(item.volume,2),item.bounding_box().size)
for key,ref in [('New shell',body),('Back',panel)]:
    print(key,round(ref.volume,2),ref.bounding_box().size)
for p in sorted((out/'CAD').glob('*.step')):
    part=import_step(p)
    print(p.name,len(part.solids()),part.is_valid)
    assert part.is_valid
