set -eu
python -u slice.py qa 03 >pink.log 2>&1
bash analyse.sh 03 >coverage03.log 2>&1
