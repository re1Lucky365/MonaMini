set -eu
python -u slice.py qa 02 >shell.log 2>&1
bash analyse.sh 02 >coverage02.log 2>&1
python -u bores.py qa >qa/bore.log 2>&1
