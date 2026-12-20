set -eu
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python plan.py -- "$PWD/qa" >plan.log 2>&1
