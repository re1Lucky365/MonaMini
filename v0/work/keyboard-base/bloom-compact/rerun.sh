#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$PWD/../bloom-finish/.venv/bin:$PATH"
mkdir -p qa/data
for item in speaker badge carrier; do cp "../bloom-finish/qa/data/$item.brep" "qa/data/$item.brep"; done
cp ../bloom-finish/trim/data/ring.brep qa/data/
bash run.sh
python -u slice.py qa 01 >panel-slice.log 2>&1
bash analyse.sh 01 >panel-coverage.log 2>&1
python -u leads.py qa >leads.log
python release.py 3
python -u throat.py qa >throat.log
report="$(dirname "$(find ../../../outputs -path '*/Screen centred/Compact/CAD/Mona - compact stereo.step' -print -quit)")/Print checks.txt"
cat throat.log new-coverage.log panel-coverage.log >>"$report"
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python render.py -- "$(cd ../../..;pwd)" "$PWD/qa" > render.log 2>&1
