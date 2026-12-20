"""Classic Four, flush underside and one continuous removable rear edge.

Run python flush_base.py <output directory>. Requires cadquery-ocp 8.
Coordinates are in the shell frame, with x and y relative to its centre.
The lower harness entry stays open until the rear plate is fitted.
"""
from screen_and_cover import *

SHELL='04 Mona - flush shell - front up'
LID='05 Mona - flush daisy back - OUTSIDE UP'
STRIP='06 Mona - optional sill for existing back'
RISE=1.75  # Centre both 100 mm enclosures on the side panels.
FLOOR=-55.95
BOTTOM=-51.75+RISE
TOP=48.25+RISE

def rail(sign,lo,hi,bottom,top,z0,z1):
    a,b=sorted((X+lo*sign,X+hi*sign))
    return box(a,Y+bottom,z0,b,Y+top,z1)

def raised_speakers(body):
    for n in (-1,1):
        # Retain the two 0.45 mm running clearances and the guide roots.
        # Lift the narrow outer lower runner. Leave the full inner lane open.
        # Taper back to the old runner before the sweep of the cable inlet.
        # Avoid recreating any of the plastic that the wire slot removed.
        z_end=-42.65 if n<0 else -34.55
        x0=X+n*44.05
        profile=[(-52.35,-80.05),(-51.2,-80.05),(BOTTOM-.45,-79.30),
                 (BOTTOM-.45,z_end-1.9),(-52.35,z_end)]
        runner=prism([(x0,Y+y,z) for y,z in profile],(n*5.95,0,0))
        body=join(body,runner)
        body=join(body,rail(n,25.15,47.15,48.60,TOP+.45,-80.05,-34.55),BRepAlgoAPI_Cut)
        # Move the vented portion of the straight side wall as a unit.
        # Extend the solid strip below it. Keep the roof and the four
        # corner bosses outside this operation.
        band=rail(n,51.,72.,-42.6,39.,-78.,-36.)
        source=join(body,band,BRepAlgoAPI_Common)
        region=rail(n,51.,72.,-42.6+RISE,39.+RISE,-78.,-36.)
        body=join(body,region,BRepAlgoAPI_Cut)
        body=clean(join(body,move(source,0,RISE)))
        check(body)
        print('Raised speaker and grille',n,RISE,flush=True)
    return body

def lower_sill(loose=False):
    # The original panel has a 0.30 mm chamfer. Overlap it in the unified
    # version. The retrofit part butts against the straight edge behind it.
    start=-54.55 if loose else -53.9
    outline=[(-46.,start),(46.,start),(46.,-54.55),(43.30,-57.25),
             (-43.30,-57.25),(-46.,-54.55)]
    if loose:
        outline=[(46.,-54.55),(43.30,-57.25),(-43.30,-57.25),(-46.,-54.55)]
    return prism([(X+x,Y+y,EXTERIOR)for x,y in outline],(0,0,3.5))

def shell_part():
    shell=step(ROOT/'CAD/02 Classic Four shell - face up.step')
    print('Original',bounds(shell),volume(shell),flush=True)
    # Reuse the swept edge of the real wire entry including both bends.
    # A section of the existing floor carries exactly that boundary. Bring
    # its upper surface from -58.65 to -55.95 before trimming the outside.
    result=shell
    for sign in (-1,1):
        a,b=sorted((X+12*sign,X+44*sign))
        layer=join(shell,box(a,Y-60.40,-84.6,b,Y-58.65,-42.65),BRepAlgoAPI_Common)
        for rise in (1.35,2.70):
            result=join(result,move(layer,0,rise))
        print('Raised floor',sign,volume(result),flush=True)
    # Keep the load-bearing shoe intact. Blend to its hidden gusset at
    # 45 degrees and continue the original 0.4 mm rear edge chamfer.
    profile=[(-80,-86),(-57.20,-86),(-57.20,-84.6),(-57.60,-84.20),
             (-57.60,-46.30),(-61.25,-42.65),(-80,-42.65)]
    cutter=prism([(X-47,Y+y,z) for y,z in profile],(94,0,0))
    result=join(result,cutter,BRepAlgoAPI_Cut)
    # A single shallow seat at the back spans the two old recessed tracks.
    # Diagonal shoulders keep at least 0.4 mm normal clearance.
    profile=[(-46.60,-54.80),(46.60,-54.80),(46.60,-54.85),
             (43.15,-58.30),(-43.15,-58.30),(-46.60,-54.85)]
    seat=prism([(X+x,Y+y,-85.)for x,y in profile],(0,0,4.95))
    result=clean(join(result,seat,BRepAlgoAPI_Cut))
    result=raised_speakers(result)
    check(result)
    assert bounds(result)==bounds(shell)
    print('Flush',bounds(result),volume(result),flush=True)
    return result

if __name__=='__main__':
    folder=Path(sys.argv[1]).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    body=shell_part()
    panel=clean(join(blank_panel(),lower_sill()))
    assert volume(join(panel,body,BRepAlgoAPI_Common))<.001
    strip=lower_sill(True)
    assert volume(join(strip,body,BRepAlgoAPI_Common))<.001
    export(body,move(body,-X,2.217459,84.6),SHELL,folder)
    export(panel,move(panel,X,-Y+1.35,-73.3,True),LID,folder)
    export(strip,move(strip,X,-Y+55.90,-80.05,True),STRIP,folder)
