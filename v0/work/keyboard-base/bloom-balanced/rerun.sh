#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$PWD/../bloom-finish/.venv/bin:$PATH"
mkdir -p qa/{data,render}
cp ../bloom-compact/qa/data/{badge,carrier,speaker,panel}.brep qa/data/
cp ../bloom-compact/qa/render/0*.stl qa/render/
cp ../bloom-compact/qa/lock.png qa/
python -u build.py qa ring body >build.log
bash test.sh
python -u proportions.py qa >proportions.log
python -u slice.py qa 03 >slim.log
bash analyse.sh 03 >coverage03.log
python lip.py >lip.log
bash shell.sh
python release.py 3
python -u throat.py qa >throat.log
cat throat.log >> "../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Balanced/CAD/Print checks.txt"
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python plan.py -- "$PWD/qa" >plan.log 2>&1
