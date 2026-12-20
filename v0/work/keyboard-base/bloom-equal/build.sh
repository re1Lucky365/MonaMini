set -eu
mkdir -p qa/{render,data}
parent="../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred"
mkdir -p "$parent/Classic Equal/CAD"
cp "$parent/Compact/CAD/03 Pink bezel - edge to edge.step" "$parent/Classic Equal/CAD/"
cp ../bloom-compact/qa/data/{badge,carrier,speaker,panel,ring}.brep qa/data/
cp ../bloom-compact/qa/render/0*.stl qa/render/
cp ../bloom-compact/qa/lock.png qa/
python -u build.py qa body >build.log 2>&1
