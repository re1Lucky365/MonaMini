set -eu
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python rear.py -- "$(cd ../../..;pwd)" "$PWD/qa" >rear.log 2>&1
