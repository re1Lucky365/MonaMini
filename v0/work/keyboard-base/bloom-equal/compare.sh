set -eu
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python compare.py -- "$(cd ../../..;pwd)" "$PWD/qa" >compare.log 2>&1
