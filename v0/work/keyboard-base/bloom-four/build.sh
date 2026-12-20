set -eu
mkdir -p qa/{render,data}
cp assets/*.brep qa/data/
cp assets/*.stl qa/render/
cp assets/lock.png qa/
python -u build.py qa ring panel body >build.log 2>&1
