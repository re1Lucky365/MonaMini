# Mona stereo enclosure

Each side has a single oblong grille with a straight middle. The 00 screen jig reproduces the bezel throat, pocket and carrier datums. Its four posts are test features only. The full screen plate includes part 03 and four reusable spacers.

The new shell and the six-screw covers share one layout. Print the daisy back (04), heart (08) or sunset (09). Fit only one using six M3 × 12 mm socket screws. Tap the 2.5 mm outer pilots M3 × 0.5 before installing electronics. These blind holes are 12.5 mm deep. Use only the matching 02 M3 shell. Earlier shells have a different rim or screw size.

The upper housing replaces the previous monitor, bezel, rear housing and carrier. Print one side frame first and reuse it if it fits. The full build needs two identical frames. Use the STEP files directly in CAD or edit the dimensions in build.py. PX and PY are the distances between mounting holes, not the box dimensions. The test and production posts share the same functions. Keep the reference speaker geometry in sync with measured changes to the ears. See Start here.html in the kit for assembly.

The optional rebuild uses Python 3.12, build123d 0.14.0, trimesh, numpy and shapely. Run from this Source folder. Rebuild writes new geometry to a separate Rebuild folder. Slice the resulting STL files after edits. The original 3MF files do not update automatically.

    python3 build.py ./scratch
    python3 assembly.py ./scratch verify export
    python3 connectors.py ./scratch
    python3 fit_checks.py ./scratch
    python3 panel_check.py ./scratch
    python3 pattern_check.py

The STEP assembly contains the actual printed enclosure parts plus simplified hardware references for packaging. Electronics, the flex of the leads, key mechanisms and speaker membranes are not detailed production models. Moving the camera or rotating the entire STEP does not change fit. Speaker circles face the inside of the grilles, with the flat side towards the Pi.

## Physical checks

The intended speaker centre spacing is 90 by 36 mm. This uses nominal dimensions from Waveshare and the two orthogonal views of a similar part in the build guide. It assumes a 10 mm recess from the acoustic face to the ear, a 2 mm flange, approximately 6.1 mm through holes and a 21.1 mm body. The four-post test is the first physical check. A blind pilot measures 3.4 mm nominal diameter and 12.2 mm depth. M4 threads need to be cut in the printed material. The screw head must have sufficient bearing on the ear. Use M2.5 × 8 mm screws for the compact Pi posts and M2.5 × 12 mm for the carrier. Use M3 × 12 mm for the rear cover. Keep both amplifier modules in the keyboard compartment.
