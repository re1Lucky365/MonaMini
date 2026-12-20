#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PATH="$PWD/../bloom-finish/.venv/bin:$PATH"
bash build.sh
bash verify.sh
python -u outline.py qa >outline.log
bash compare.sh
bash finish.sh
