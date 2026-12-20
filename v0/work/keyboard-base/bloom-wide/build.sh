set -eu
mkdir -p qa/{render,data}
parent="../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred"
mkdir -p "$parent/Wide/CAD"
cp "$parent/Balanced/CAD/03 Slim pink bezel.step" "$parent/Wide/CAD/"
cp ../bloom-balanced/qa/data/{badge,carrier,speaker,panel,ring}.brep qa/data/
cp ../bloom-balanced/qa/render/0*.stl qa/render/
cp ../bloom-balanced/qa/lock.png qa/
python -u build.py qa body > build.log 2>&1
