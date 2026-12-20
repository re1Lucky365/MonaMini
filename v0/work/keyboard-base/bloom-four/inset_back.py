"""Classic Four with a recessed stock backplate and an integral lower rim.

Run python inset_back.py <scratch>/Print with cadquery-ocp 8.  The existing
no-notch cover is used directly and is kept at its original assembly datum.
"""
from flush_base import (X, Y, FLOOR, ROOT, BRepAlgoAPI_Common, BRepAlgoAPI_Cut,
    bounds, check, clean, export, join, move, prism, shell_part, step, volume)
from pathlib import Path
import sys

INSET='07 Mona - inset shell - front up'
SLOT_X=-29.35
SLOT_W=5.8
MOUTH=-54.95
REAR=-84.6
SEAT=-80.05
RAMP_END=-78.35

def rim(body):
    # Continue the existing 0.4 mm rear chamfer and 109.9 mm high pocket.
    # The top of the rim drops away from the leads as they slide inside.
    # Trim back the two walls alongside the slot where the harness flares.
    # Above the bottom passage the original swept cut widens to 15.3 mm.
    # Keep material continuous across the mouth to avoid a thin ledge.
    profile=[(-57.20,REAR),(-57.60,-84.2),(-57.60,RAMP_END),
             (FLOOR,RAMP_END),(MOUTH,SEAT),(MOUTH,REAR)]
    insert=prism([(X-47,Y+y,z) for y,z in profile],(94,0,0))
    # Short bevel at both ends softens the run-in from either direction.
    a,b=SLOT_X-SLOT_W/2,SLOT_X+SLOT_W/2
    entry=[(a-.55,REAR-.05),(b+.55,REAR-.05),(b,REAR+.5),
           (b,-80.25),(b+1.95,RAMP_END+.05),(a-1.95,RAMP_END+.05),
           (a,-80.25),(a,REAR+.5)]
    slot=prism([(x,Y-60.,z) for x,z in entry],(0,7.,0))
    solid=clean(join(body,join(insert,slot,BRepAlgoAPI_Cut)))
    check(solid)
    assert bounds(solid)==bounds(body)
    assert abs(volume(join(solid,slot,BRepAlgoAPI_Common))) < .001
    return solid

def main(folder):
    folder.mkdir(parents=True,exist_ok=True)
    body=rim(shell_part())
    cover=step(ROOT/'Flat back/01 Daisy back - face down - no notch.step')
    assert abs(volume(join(cover,body,BRepAlgoAPI_Common)))<.001
    assert abs(bounds(cover)[2]-bounds(body)[2]-1.05)<.001
    export(body,move(body,-X,2.217459,84.6),INSET,folder)

if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
