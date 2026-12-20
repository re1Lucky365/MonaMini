#!/usr/bin/env python3
"""Expose the attached Pico's eight switches and BOOTSEL as local Linux keys."""
import errno
import socket
import sys
import time
from pathlib import Path

from dial_audio import ADDRESS, COMMANDS


def uart4_device():
    dt = Path("/sys/firmware/devicetree/base")
    symbols = dt / "__symbols__"
    node = next((symbols / n for n in ("rp1_uart4", "uart4") if (symbols / n).is_file()), None)
    if node is None:
        raise RuntimeError("Pi 5 UART4 device-tree symbol missing.")
    name = node.read_bytes().rstrip(b"\0").decode()
    target = (dt / name.lstrip("/")).resolve()
    for tty in Path("/sys/class/tty").glob("ttyAMA*"):
        for parent in (tty.resolve(), *tty.resolve().parents):
            link = parent / "of_node"
            if link.is_symlink() and link.resolve() == target:
                return "/dev/" + tty.name
    raise RuntimeError("UART4 is unavailable. Enable the uart4-pi5 overlay and reboot.")


def read_frames(buffer):
    while len(buffer) >= 5:
        if buffer[:2] != b"\xa5\x5a":
            del buffer[0]
            continue
        low, high, check = buffer[2:5]
        key_frame = high <= 1
        dial_frame = high == 0x80 and low in COMMANDS
        if not (key_frame or dial_frame) or check != (0xff ^ low ^ high):
            del buffer[0]
            continue
        del buffer[:5]
        yield ("keys", low | high << 8) if key_frame else ("dial", low)


def update_keys(keyboard, codes, old, new, event_type):
    changed = old ^ new
    for i, code in enumerate(codes):
        if changed & (1 << i):
            keyboard.write(event_type, code, int(bool(new & (1 << i))))
    if changed:
        keyboard.syn()


def main():
    import serial
    from evdev import UInput, ecodes as ev

    codes = [getattr(ev, f"KEY_{n}") for n in range(1, 9)] + [ev.KEY_F13]
    port = sys.argv[1] if len(sys.argv) > 1 else uart4_device()
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as audio, \
            serial.Serial(port, 115200, timeout=0.1, exclusive=True) as uart, \
            UInput({ev.EV_KEY: codes}, name="Mona Pico GPIO Keypad") as keyboard:
        state = 0
        buffer = bytearray()
        last = time.monotonic()
        try:
            while True:
                buffer.extend(uart.read(min(256, max(1, uart.in_waiting))))
                for kind, value in read_frames(buffer):
                    if kind == "dial":
                        try:
                            audio.sendto(bytes([value]), socket.MSG_DONTWAIT, ADDRESS)
                        except OSError as exc:
                            # Discard stale turns while the audio session is offline or busy.
                            if exc.errno not in (errno.ECONNREFUSED, errno.ENOENT, errno.EAGAIN, errno.ENOBUFS):
                                raise
                    else:
                        update_keys(keyboard, codes, state, value, ev.EV_KEY)
                        state, last = value, time.monotonic()
                if state and time.monotonic() - last > 0.5:
                    update_keys(keyboard, codes, state, 0, ev.EV_KEY)
                    state = 0
        finally:
            update_keys(keyboard, codes, state, 0, ev.EV_KEY)


if __name__ == "__main__":
    main()
