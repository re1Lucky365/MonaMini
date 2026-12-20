# Mona with an upward USB-A elbow

The finished prints and STEP files live in the Tilt folder beside Rear power. Reuse the original pink surround, keyboard, floor, orange pin, badge, M4 C frames, and 04B rear. The new carrier has a 92.5 × 81 mm bounding box and a mirrored 47 mm wide cable relief in each edge. The two new parts must use the same hole pattern. The previous case and carrier remain unchanged.

The assembly uses +X to the viewer's right, +Y up and +Z toward the viewer. The old shoe and lock retain their original world positions. The shell tilts back another 14° about a local pivot at Y −56, Z −22 and rises 4.8 mm in the original dock frame. Its four straight receiver faces share Z −28.3. The USB-side upper hole moved from X −55.5 to −45.5 at Y 41.0. The 3 mm bore is the tested nominal printed diameter. Gauge screw grip and fit on the physical parts.

Use the project environment with Python 3.12, build123d 0.14, trimesh, scipy, numpy and Pillow. This variant reuses the existing keyboard data, archived 04B, parts from bloom-rear-power/assets and local P2S presets. From this directory, the following refreshes only Tilt. Blender and Bambu Studio are required for rendering and slicing respectively.

```sh
project="$(cd ../../.. && pwd)"
source_dir="$PWD"
scratch="$(mktemp -d)"
python3 prepare.py "$scratch"
python3 build.py "$scratch" B body
python3 fit.py "$scratch"
python3 liner.py "$scratch"
python3 confirm.py "$scratch" | tee "$scratch/checklatest.log"
python3 assembly.py "$scratch" export
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python render.py -- "$project" --metal "$scratch"
python3 plates.py "$scratch" 00 01 02 03
for n in 00 01 02 03; do
  (cd "$scratch/$n" && python3 "$source_dir/pathread.py")
done
(cd "$scratch" && python3 "$source_dir/coverage.py" 00 01 02 03 && python3 "$source_dir/support_qa.py" 02 > support3.log && python3 "$source_dir/axes.py" 02 > axes.log && python3 "$source_dir/carrier_check.py" 01 > postsB.log)
python3 release.py "$scratch"
```

The tilt angle is fixed for this design. The shape of the concealed socket roofs, analysis coordinates and case fit checks depend on the choice of angle. Rerun all tests after any change. The layer check samples XY toolpaths and searches for disconnected islands and bridge runs. It cannot predict bed adhesion, material behaviour or actual fit.
