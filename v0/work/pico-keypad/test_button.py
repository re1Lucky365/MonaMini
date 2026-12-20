import os
import select
import struct
import sys
import time
from pathlib import Path

event_format = struct.Struct("@llHHi")
deadline = time.monotonic() + 240
while time.monotonic() < deadline:
    for event in Path("/sys/class/input").glob("event*"):
        usb = next((parent for parent in event.resolve().parents if (parent / "idVendor").exists()), None)
        if usb is None or (usb / "idVendor").read_text().strip() != "cafe":
            continue
        if (usb / "idProduct").read_text().strip() == "4004" and (usb / "product").read_text().strip() == "Pico 2 Keypad":
            device = Path("/dev/input") / event.name
            break
    else:
        time.sleep(0.15)
        continue
    break
else:
    sys.exit("Pico 2 Keypad has not appeared on Mona")

with device.open("rb", buffering=0) as stream:
    print(f"Listening for F13 on {device}", flush=True)
    seen_press = False
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        if not select.select([stream], [], [], max(0, deadline - time.monotonic()))[0]:
            break
        chunk = os.read(stream.fileno(), event_format.size * 32)
        if not chunk:
            sys.exit("Pico disconnected")
        for _, _, kind, code, value in event_format.iter_unpack(chunk):
            if kind == 1 and code == 183:
                if value == 1:
                    print("F13 pressed", flush=True)
                    seen_press = True
                elif value == 0 and seen_press:
                    print("F13 released", flush=True)
                    sys.exit(0)
sys.exit("Physical key press and release not captured")
