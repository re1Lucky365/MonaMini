#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ "$(id -u)" = 0 ]; then
    echo "Run as Mona's audio user in her normal login session." >&2
    exit 1
fi
if ! tr -d '\000' </proc/device-tree/model | grep -q 'Raspberry Pi 5'; then
    echo "This installer uses the Raspberry Pi 5 internal UART4 link." >&2
    exit 1
fi
systemctl --user show-environment >/dev/null
if ! /usr/bin/python3 -c 'import evdev, serial' 2>/dev/null || ! command -v wpctl >/dev/null; then
    sudo apt-get install -y python3-evdev python3-serial wireplumber
fi
cfg=/boot/firmware/config.txt
if ! grep -Eq '^[[:space:]]*dtoverlay=uart4-pi5([,#[:space:]]|$)' "$cfg"; then
    sudo cp -n "$cfg" "$cfg.before-mona-ky040"
    printf '\n[pi5]\ndtoverlay=uart4-pi5\n[all]\n' | sudo tee -a "$cfg" >/dev/null
fi
for module in keypad_bridge.py dial_audio.py; do
    sudo install -D -m 0644 "$module" "/usr/local/lib/mona-pico/$module"
done
sudo install -m 0644 mona-pico-keypad.service /etc/systemd/system/
install -D -m 0644 mona-dial-volume.service "$HOME/.config/systemd/user/mona-dial-volume.service"
sudo modprobe uinput
sudo systemctl daemon-reload
systemctl --user daemon-reload
systemctl --user enable mona-dial-volume.service
systemctl --user restart mona-dial-volume.service
sudo systemctl enable mona-pico-keypad.service
if /usr/bin/python3 -c 'import keypad_bridge as b; b.uart4_device()' 2>/dev/null; then
    sudo systemctl restart mona-pico-keypad.service
    echo "Keypad bridge and volume listener installed."
else
    echo "Volume listener installed. Reboot the Pi to activate UART4, then check mona-pico-keypad.service."
fi
