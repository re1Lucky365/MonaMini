set -eu
mkdir -p qa/{render,data}
cp ../bloom-classic/qa/data/{badge,carrier,speaker,panel}.brep qa/data/
cp ../bloom-classic/qa/render/0*.stl qa/render/
cp ../bloom-classic/qa/lock.png qa/
python -u build.py qa ring body >build.log 2>&1
