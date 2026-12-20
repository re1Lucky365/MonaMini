set -eu
python -u slice.py qa 03 02 >slice.log 2>&1
bash analyse.sh 03 02 >coverage.log 2>&1
python -u bores.py qa >qa/bore.log
