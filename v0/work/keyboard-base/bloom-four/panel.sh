set -eu
python -u slice.py qa 01 >panel.log 2>&1
bash analyse.sh 01 >coverage01.log 2>&1
