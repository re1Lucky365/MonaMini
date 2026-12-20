# Mona stereo enclosure

The upper housing replaces the previous monitor, bezel, rear housing and carrier. Print one side frame first and reuse it if it fits. The full build needs two identical frames. Use the STEP files directly in CAD or edit the dimensions in build.py. PX and PY are the distances between mounting holes, not the box dimensions. The test and production posts share the same functions. Keep the reference speaker geometry in sync with measured changes to the ears. See Start here.html in the kit for assembly.

The optional rebuild uses Python 3.12, build123d 0.14.0, trimesh and numpy. Run from this Source folder. Rebuild writes new geometry to a separate Rebuild folder. Slice the resulting STL files after edits. The original 3MF files do not update automatically.

    python3 build.py ./scratch
    python3 assembly.py ./scratch verify export
    python3 connectors.py ./scratch

The STEP assembly contains the actual printed enclosure parts plus simplified hardware references for packaging. Electronics, the flex of the leads, key mechanisms and speaker membranes are not detailed production models. Moving the camera or rotating the entire STEP does not change fit. Speaker circles face the inside of the grilles, with the flat side towards the Pi.

## Physical checks

The intended speaker centre spacing is 90 by 36 mm. This uses nominal dimensions from Waveshare and the two orthogonal views of a similar part in the build guide. It assumes a 10 mm recess from the acoustic face to the ear, a 2 mm flange, approximately 6.1 mm through holes and a 21.1 mm body. The four-post test is the first physical check. A blind pilot measures 3.4 mm nominal diameter and 12.2 mm depth. M4 threads need to be cut in the printed material. The screw head must have sufficient bearing on the ear. Use M2.5 × 8 mm screws for the compact Pi posts and M2.5 × 12 mm for the carrier and rear housing.
