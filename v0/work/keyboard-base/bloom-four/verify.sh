set -eu
bash panel.sh &
r=$!
bash shell.sh &
s=$!
bash pink.sh &
p=$!
bash test.sh &
t=$!
wait "$t"
python -u proportions.py qa >proportions.log 2>&1 &
m=$!
bash plan.sh
wait "$r"
wait "$s"
wait "$p"
wait "$m"
bash rear.sh
