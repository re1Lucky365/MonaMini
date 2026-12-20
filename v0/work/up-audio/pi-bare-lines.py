import fcntl
import os
import struct
import time
from contextlib import ExitStack
from pathlib import Path

assert Path('/etc/hostname').read_text().strip() == 'mona'
assert b'Raspberry Pi 5' in Path('/proc/device-tree/model').read_bytes()

def configure(fd, output_low):
    config = bytearray(272)
    flags = 8 if output_low else 4
    struct.pack_into('Q', config, 0, flags | 256)
    if output_low:
        struct.pack_into('I', config, 8, 1)
        struct.pack_into('IIQQ', config, 32, 2, 0, 0, 1)
    fcntl.ioctl(fd, 0xc110b40d, config)

def observe(fd):
    values = bytearray(struct.pack('QQ', 0, 1))
    fcntl.ioctl(fd, 0xc010b40e, values)
    return struct.unpack_from('Q', values)[0] & 1

with ExitStack() as cleanup:
    chip = cleanup.enter_context(open('/dev/gpiochip0', 'rb', buffering=0))
    pins = []
    for offset in (2, 3):
        request = bytearray(592)
        struct.pack_into('I', request, 0, offset)
        request[256:264] = b'hatcheck'
        struct.pack_into('Q', request, 288, 4 | 256)
        struct.pack_into('I', request, 560, 1)
        fcntl.ioctl(chip, 0xc250b407, request)
        fd = struct.unpack_from('i', request, 588)[0]
        cleanup.callback(os.close, fd)
        cleanup.callback(configure, fd, False)
        pins.append(fd)
    for target in (None, 0, None, 1, None):
        try:
            if target is not None:
                configure(pins[target], True)
            time.sleep(.0003)
            print(['SDA low', 'SCL low'][target] if target is not None else 'Released', [observe(p) for p in pins])
        finally:
            if target is not None:
                configure(pins[target], False)
