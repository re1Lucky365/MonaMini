#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ -x "$PWD/../bloom-finish/.venv/bin/python" ]; then export PATH="$PWD/../bloom-finish/.venv/bin:$PATH"; fi
bash build.sh
python -u outline.py qa >outline.log &
o=$!
bash verify.sh
wait "$o"
bash finish.sh
