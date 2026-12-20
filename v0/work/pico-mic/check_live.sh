#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmpdir=$(mktemp -d)
trap 'rm -f "$tmpdir/meter"; rmdir "$tmpdir"' EXIT
clang -O2 -Wall check_live.c -I/opt/homebrew/opt/portaudio/include -I/opt/homebrew/opt/libusb/include/libusb-1.0 -L/opt/homebrew/opt/portaudio/lib -L/opt/homebrew/opt/libusb/lib -lportaudio -lusb-1.0 -framework CoreAudio -o "$tmpdir/meter"
"$tmpdir/meter" "$@"
