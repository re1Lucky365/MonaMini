set -eu
here="$PWD"
python -u close_fit.py trim > trim/cad.log 2>&1
sed -e "s@/Tilt/Screen centred'@/Tilt/Screen centred/Edge to edge'@" -e "s/if pink else '#F5DEB8'/if not shell else '#F5DEB8'/" slice.py > slice_trim.py
python -u slice_trim.py trim 00 01 > trim/slice.log 2>&1
for i in 00 01; do
 (cd "trim/$i"; python "$here"/../bloom-tilt/pathread.py)
 (cd trim; python "$here"/coverage.py "$i") > "trim/$i/check.log"
done
