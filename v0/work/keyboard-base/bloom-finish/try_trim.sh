set -e
name="$1"
mkdir -p "$name"
here="$PWD"
sed "s/support_object_xy_distance='0.36'/support_object_xy_distance='$2'/;s/support_style='snug'/support_style='$3'/;s/support_type='normal(auto)'/support_type='normal(auto)'/;s/support_threshold_angle='45'/support_threshold_angle='50'/" slice_trim.py > "$name.py"
python -u "$name.py" "$name" 01 > "$name/slice.log" 2>&1
(cd "$name/01"; python "$here"/../bloom-tilt/pathread.py)
(cd "$name"; python "$here"/coverage.py 01) > "$name/01/check.log"
python diagnostic.py "$name" |cut -c1-140; cat "$name/01/check.log"
