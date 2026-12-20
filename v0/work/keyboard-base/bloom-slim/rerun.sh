#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$PWD/../bloom-finish/.venv/bin:$PATH"
bash build.sh
python -u outline.py qa >outline.log &
o=$!
bash verify.sh
wait "$o"
bash finish.sh
