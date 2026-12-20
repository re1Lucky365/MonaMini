set -eu
python -u build.py qa panel body > build.log 2>&1
python -u check.py qa > check.log 2>&1 &
a=$!
python -u insertion.py qa > travel.log 2>&1 &
b=$!
python -u assembly.py qa > assemble.log 2>&1 &
c=$!
python -u coupon.py qa > trial.log 2>&1
python -u slice.py qa 02 00 >new-slice.log 2>&1
bash analyse.sh 02 00 >new-coverage.log 2>&1
python bores.py qa >qa/bore.log
wait "$a"; wait "$b"; wait "$c"
