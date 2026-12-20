set -eu
here="$PWD"
for m in "$@"; do
 (cd "$here/qa/$m"; python "$here"/../bloom-tilt/pathread.py)
 (cd "$here/qa"; python "$here"/../bloom-tilt/coverage.py "$m")
done
