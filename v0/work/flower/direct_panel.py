import array
import fcntl
import json
import os
import struct
import time
from pathlib import Path

def output_pin(chip, offset, initial):
    r = bytearray(592)
    struct.pack_into("I", r, 0, offset)
    r[256:264] = b"lcd-test"
    struct.pack_into("QI", r, 288, 8, 1)
    struct.pack_into("IIQQ", r, 320, 2, 0, initial, 1)
    struct.pack_into("I", r, 560, 1)
    fcntl.ioctl(chip, 0xc250b407, r)
    return struct.unpack_from("i", r, 588)[0]

def level(handle, value):
    fcntl.ioctl(handle, 0xc010b40f, struct.pack("QQ",value,1))

frame = array.array("H")
frame.frombytes(Path("/tmp/up-cosmos.rgb565").read_bytes())
assert len(frame) == 480*320
frame.byteswap()
pixels = frame.tobytes()
program = json.loads(Path("/tmp/up-flower-test/tft35a-init.json").read_text())
def lcd_gpio_chip():
    for device in sorted(Path("/dev").glob("gpiochip*")):
        with device.open("rb", buffering=0) as chip:
            info = bytearray(68)
            fcntl.ioctl(chip, 0x8044b401, info)
            _, label, count = struct.unpack("32s32sI", info)
            if label.rstrip(b"\0") == b"Raspberry Pi compatible UP GPIO" and count == 28:
                return device
    raise RuntimeError("UP header GPIO chip is unavailable")

with lcd_gpio_chip().open("rb",buffering=0) as chip, open("/dev/spidev35.0","wb",buffering=0) as spi:
    dc = output_pin(chip,24,1)
    rst = output_pin(chip,25,1)
    fcntl.ioctl(spi, 0x40046b04, struct.pack("I",500000))
    def words(data):
        return b"".join(bytes((0,b)) for b in data)
    def cmd(number, data=()):
        level(dc,0)
        spi.write(bytes((0,number)))
        level(dc,1)
        if data:
            spi.write(words(data))
    time.sleep(.15)
    level(rst,0)
    time.sleep(.15)
    level(rst,1)
    time.sleep(.18)
    i = 0
    while i < len(program):
        instr = program[i]
        i += 1
        if instr >> 24 == 2:
            time.sleep((instr & 0xffff)/1000)
            continue
        assert instr >> 24 == 1
        params = []
        while i < len(program) and program[i] < 256:
            params.append(program[i])
            i += 1
        cmd(instr & 255, params)
    time.sleep(.15)
    print("Panel reset; vendor initialization complete.", flush=True)
    for y in range(0,320,4):
        cmd(0x2a, (0,0,1,223))
        cmd(0x2b, (y >> 8,y & 255,(y+3) >> 8,(y+3) & 255))
        cmd(0x2c)
        size = spi.write(pixels[y*960:(y+4)*960])
        assert size == 3840
        if (y + 4) % 80 == 0:
            print(f"Sent {y + 4} of 320 rows.", flush=True)
    print("Full flower sent using the panel vendor's startup sequence.",flush=True)
    while True:
        time.sleep(3600)
