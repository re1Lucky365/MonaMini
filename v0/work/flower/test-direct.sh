#!/bin/sh
set -eu
cd /tmp/up-flower-test
device=/sys/bus/spi/devices/spi35.0
drivers=/sys/bus/spi/drivers
[ "$(cat "$device/modalias")" = spi:ili9486 ]
[ "$(basename "$(readlink -f "$device/driver")")" = ili9486 ]
[ "$(wc -c </tmp/up-cosmos.rgb565)" -eq 307200 ]
modprobe spidev
for process in $(pidof python3 || true); do
    if tr '\000' ' ' < "/proc/$process/cmdline" | grep -Fxq 'python3 /tmp/up-present-flower.py '; then
        kill -TERM "$process"
    fi
done
restore() {
    if [ "$(basename "$(readlink -f "$device/driver")")" = spidev ]; then echo spi35.0 > "$drivers/spidev/unbind"; fi
    printf '\n' > "$device/driver_override"
    if [ ! -L "$device/driver" ]; then echo spi35.0 > "$drivers/ili9486/bind"; fi
}
trap restore EXIT
echo spi35.0 > "$drivers/ili9486/unbind"
echo spidev > "$device/driver_override"
echo spi35.0 > "$drivers/spidev/bind"
for i in $(seq 1 20); do [ -c /dev/spidev35.0 ] && break; sleep 0.1; done
python3 -u ./direct_panel.py
