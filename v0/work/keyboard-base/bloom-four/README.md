# Classic Four

The current 3.5-inch monitor has a 22° shell, an inset four-screw back, a centred pink bezel, raised stereo speakers and fifteen parallel roof slots. The [revised B carrier](<../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Flush base/01 Mona - LCD 1 mm right - carrier B.3mf>) moves the LCD 1 mm to the right.

## Inset back and raised speakers

[Current shell and original daisy plate](<../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/README.md>) · [Rear view](<../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Inset back/Preview/Inset rear.png>)

Use Python 3.12 with cadquery-ocp 8 and the existing Classic Four files. From this directory:

```sh
out="$(mktemp -d)"
python screen_and_cover.py "$out/Print" carrier
python inset_back.py "$out/Print"
python check_screen_and_cover.py "$out/Print" --inset --reference
/Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 1 -P check_flush_wires.py -- --inset "$out"
python slice_screen_and_cover.py "$out" 07
parser="$PWD/../bloom-tilt/pathread.py"
(cd "$out/07" && python "$parser")
python coverage.py "$out/07"
```

Plate 07 includes three non-printing support blockers in the 3MF. The 18° bridge direction shortens the spans near the front rim. The check uses the saved P2S orientation and plate position. It looks for support crossing the side and roof grilles, missing interface under the front, and disconnected starts. Use the locally generated toolpaths for this check. Inspect the preview again after changing slicer settings or moving the shell.

## Raised speakers and flush base

[Fit and printing guide](<../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Flush base/README.md>) · [Closed back](<../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Flush base/Preview/Cabled rear.png>) · [Open back](<../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Four/Flush base/Preview/Open rear.png>)

This revision uses the Classic Four STEP files and the USB up B carrier. Use Python 3.12 with cadquery-ocp 8. From this directory, run the following in a scratch folder. The last two commands require Blender and Bambu Studio on macOS, respectively.

```sh
out="$(mktemp -d)"
python screen_and_cover.py "$out/Print"
python flush_base.py "$out/Print"
python check_screen_and_cover.py "$out/Print" --flush --reference
/Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 1 -P check_flush_wires.py -- "$out"
python slice_screen_and_cover.py "$out" 01 04 05 06
```

Use the current Faster shell project as the source of the shell profile. Keep the previous no-notch cover and original body files available. The optional plate 03 is solely for masking the gaps in an original shell.

## Reproduce the parts

Use Python 3.12 in a dedicated environment with build123d 0.14.0, trimesh, NumPy, SciPy and Pillow. Run in this directory from a clean checkout. These commands overwrite the Classic Four exports.

```sh
bash build.sh
python assembly.py qa
python check.py qa
python seat.py qa
python insertion.py qa
python leads.py qa
python proportions.py qa
python outline.py qa
```

For CAD, rendering, slicing and validation together, run `bash rerun.sh`. Rendering uses Blender on macOS. The print recipes use the Bambu Studio CLI with the P2S 0.4 mm profile. They do not send jobs. The scripts expect the applications in /Applications and use the pre-existing keyboard, flower, and printer profiles elsewhere in this tree. Keep the earlier Classic and Classic Centred reference geometry for the regression checks. Never load pickled toolpath caches from other machines.

The local X axis points right as viewed from the front, Y points up, and Z points out of the screen. The mounting pattern moves with the screen assembly. The saved carrier shape in assets is the USB up B plate translated into the case reference frame. The archived variants have their own generations of fixtures and may require intermediate files. Use this folder for current work.
