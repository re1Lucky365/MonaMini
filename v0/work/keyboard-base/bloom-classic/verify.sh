set -eu
bash shell.sh &
s=$!
bash test.sh &
t=$!
python -u proportions.py qa >proportions.log 2>&1
wait "$t"
bash plan.sh
wait "$s"
