#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$PWD/../bloom-finish/.venv/bin:$PATH"
bash build.sh
python -u outline.py qa >outline.log &
outline=$!
bash verify.sh
wait "$outline"
bash finish.sh
bash compare.sh
