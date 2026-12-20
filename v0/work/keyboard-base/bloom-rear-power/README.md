# Rear power enclosure

Run the following commands in this directory from a clean checkout. They overwrite the exports in the Rear power folder. Dimensions are in millimetres. The local monitor axes are X to the right when facing the screen, Y up and Z towards the viewer. The 15 roof vents and the longest side slits span Z −77.45 to −38.45.

Use Python 3.12 with build123d 0.14.0, NumPy and trimesh 5.2.4. The preserved fit references under assets include the full-post B carrier, M4 C thread geometry, speaker envelope, trim and the pre-slot baseline for regression testing. Numeric dimensions in build.py govern the new shell and all three backs.

```sh
export cad="$(cd .. && pwd)"
export project="$(cd ../../.. && pwd)"
export kit="$project/outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Rear power"
export scratch="$(mktemp -d)"
export qa="$scratch/complete-plates"
python3 prepare.py "$scratch"
python3 build.py "$scratch" body panel variants
python3 assembly.py "$scratch" power verify export
python3 panel_check.py "$scratch"
python3 check_slot.py "$scratch"
```

The following optional steps use macOS, Bambu Studio, the included P2S presets and Blender with Metal. Set your own device and material before printing. The geometry checks work without a printer.

```sh
python3 finish.py "$scratch" 90
cp "$scratch/finish/90/checked.3mf" "$kit/Print/02 Mona - upright.3mf"
python3 placement_check.py "$scratch" 90
python3 finish.py "$scratch" 180
cp "$scratch/finish/180/checked.3mf" "$kit/Print/02 Mona - front on raft.3mf"
python3 fit_sample.py "$scratch"
python3 slice.py "$scratch" 04
python3 case_plates.py --upright
python3 verify_case_plates.py --upright
python3 check_print.py --upright
export qa="$scratch/face-down-plates"
python3 case_plates.py
python3 verify_case_plates.py
python3 check_print.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python render.py -- "$project" --metal "$scratch"
```

Run from the work tree so the older keyboard and carrier geometry are available. The copies of the scripts in the kit are for reference. Use the two current plates together. All six rear screws and the four outer carrier screws are M3 with a 6 mm length under the head.

## Outside-up daisy cover

With the baseline CAD data and two-plate upright project built above, run these steps from this directory. The alternative writes a standalone 04B project. The original 04 and both two-plate projects stay intact.

```sh
python3 face_up_back.py "$scratch" --slice
python3 check_face_up_back.py "$scratch"
python3 check_back_print.py
```

The assembly STEP for the original kit uses the recessed-web cover. For the alternative use the 04B STEP in the same local coordinates. Its STL and print project already face outwards on top.
