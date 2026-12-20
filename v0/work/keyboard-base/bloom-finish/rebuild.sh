#!/bin/bash
# Local rebuild only. Activate .venv and run here from the bloom-finish directory.
set -euo pipefail
here="$PWD"
python prepare.py qa
python existing.py qa
python build.py qa test ring body
python slice.py qa 00 01
bash analyse.sh 00 01 > qa/smallcheck.log
mkdir -p final
python -u final.py final 02 > final/slice.log
(cd final/02; python "$here"/../bloom-tilt/pathread.py)
(cd final; python "$here"/coverage.py 02) > final/coverage.log
python bores.py final > final/bore.log
python -u insertion.py qa > final/sweep.log
(python -u confirm.py qa && python -u assembly.py qa export) > final/verify.log
python release.py 3
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python render.py -- "$(cd ../../..;pwd)" "$PWD/qa" > render.log 2>&1
