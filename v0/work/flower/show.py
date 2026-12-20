import fcntl
import hashlib
import mmap
import os
import struct
import time
from pathlib import Path

frame = Path("/tmp/up-cosmos.rgb565").read_bytes()
panel = Path("/sys/class/graphics/fb0")
assert (panel / "name").read_text().strip() == "ili9486drmfb"
assert (panel / "virtual_size").read_text().strip() == "480,320"
assert len(frame) == int((panel / "stride").read_text()) * 320
statdir = Path("/sys/bus/spi/devices/spi35.0/statistics")
def counter(name):
    return int((statdir / name).read_text())

with open("/dev/tty8", "rb+", buffering=0) as vt, open("/dev/fb0", "rb+", buffering=0) as fb:
    fcntl.ioctl(fb, 0x4610, struct.pack("II", 8, 0))  # FBIOPUT_CON2FBMAP
    fcntl.ioctl(vt, 0x5606, 8)  # VT_ACTIVATE
    fcntl.ioctl(vt, 0x5607, 8)  # VT_WAITACTIVE
    fcntl.ioctl(vt, 0x4B3A, 1)  # KDSETMODE, KD_GRAPHICS
    fcntl.ioctl(fb, 0x4611, 0)  # FBIOBLANK, FB_BLANK_UNBLANK
    sent = counter("bytes_tx")
    errors = counter("errors")
    with mmap.mmap(fb.fileno(), len(frame)) as pixels:
        pixels[:] = frame
        pixels.flush()
        for i in range(60):
            time.sleep(1)
            if counter("bytes_tx") - sent >= len(frame):
                break
        print("Transferred on LCD SPI bus:", counter("bytes_tx") - sent, "bytes. New errors:", counter("errors") - errors)
        print("Flower still in framebuffer:", pixels[:] == frame, flush=True)
