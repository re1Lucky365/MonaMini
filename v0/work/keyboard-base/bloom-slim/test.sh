set -eu
python -u check.py qa >check.log 2>&1 &
a=$!
python -u insertion.py qa >travel.log 2>&1 &
b=$!
python -u assembly.py qa >assemble.log 2>&1
(bash compare.sh && bash render.sh) &
c=$!
python -u leads.py qa >leads.log 2>&1
wait "$a"; wait "$b"; wait "$c"
