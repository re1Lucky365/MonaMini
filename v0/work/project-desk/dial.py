"""Read Mona's vendor dial counters and show the restored speaker level."""

import asyncio
import ctypes as c
import fcntl
import logging
from pathlib import Path

from volume import Volume

log = logging.getLogger(__name__)


class Control(c.Structure):
    _fields_ = [
        ("direction", c.c_uint8),
        ("request", c.c_uint8),
        ("value", c.c_uint16),
        ("index", c.c_uint16),
        ("length", c.c_uint16),
        ("timeout", c.c_uint32),
        ("data", c.c_void_p),
    ]


def device():
    for vendor in Path("/sys/bus/usb/devices").glob("*/idVendor"):
        path = vendor.parent

        def read(key, path=path):
            return (path / key).read_text().strip()

        try:
            if (read("idVendor"), read("idProduct")) != ("cafe", "4004"):
                continue
            if (read("manufacturer"), read("product")) != ("Mona", "Pico 2 Keypad"):
                continue
            return Path(f"/dev/bus/usb/{int(read('busnum')):03}/{int(read('devnum')):03}")
        except (ValueError, OSError):
            continue


def sample(fd):
    data = (c.c_uint32 * 7)()
    ctl = Control(0xC0, 0x53, 0, 0, c.sizeof(data), 160, c.addressof(data))
    # USBDEVFS_CONTROL on Linux arm64.
    n = fcntl.ioctl(fd, 0xC0005500 | (c.sizeof(ctl) << 16), ctl)
    if n != c.sizeof(data) or data[5] > 1:
        raise OSError("Unexpected response from keypad")
    db = c.c_int32(data[4]).value
    if not -48 <= db <= 0 or db % 2:
        raise OSError("Invalid dial level")
    # -48 dB is still audible. Only the firmware mute bit means silent.
    return (25 + db // 2, bool(data[5]), data[6])


def read_level(volume, fd):
    return volume.update(sample(fd))


def restore():
    """Apply the last level as Desk starts, before loading models or opening apps."""
    path = device()
    if path:
        with path.open("r+b", buffering=0) as f:
            read_level(Volume(), f.fileno())


async def monitor(screen):
    """Reconcile the dial before reporting a fresh level, including on the lock screen."""
    while True:
        path = device() if screen.connected else None
        if path:
            try:
                with path.open("r+b", buffering=0) as f:
                    volume = await asyncio.to_thread(Volume)

                    while screen.connected:
                        value = await asyncio.to_thread(read_level, volume, f.fileno())
                        screen.dial_update(value)
                        await asyncio.sleep(0.09)
            except OSError as exc:
                log.warning("Retrying Pico volume after %s", exc)
        screen.dial_update(None)
        await asyncio.sleep(1.0)


if __name__ == "__main__":
    restore()
