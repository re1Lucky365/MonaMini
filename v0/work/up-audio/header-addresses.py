import fcntl
import os
import struct
import time
from contextlib import ExitStack
from pathlib import Path

assert "gpiochip1: 28 GPIOs, parent: platform/upboard-pinctrl, Raspberry Pi compatible UP GPIO" in Path("/sys/kernel/debug/gpio").read_text()
class OpenDrain:
    def __init__(self, chip, offset):
        request = bytearray(592)
        struct.pack_into("I", request, 0, offset)
        request[256:266] = b"wm8960test"
        struct.pack_into("Q", request, 288, 4)
        struct.pack_into("I", request, 560, 1)
        fcntl.ioctl(chip, 0xc250b407, request)
        self.handle = struct.unpack_from("i", request, 588)[0]
    def release(self):
        fcntl.ioctl(self.handle, 0xc110b40d, struct.pack("Q264x", 4))
    def low(self):
        fcntl.ioctl(self.handle, 0xc110b40d, struct.pack("Q264x", 8))
    def level(self):
        packet = bytearray(struct.pack("QQ", 0, 1))
        fcntl.ioctl(self.handle, 0xc010b40e, packet)
        return struct.unpack_from("Q", packet)[0] & 1

with ExitStack() as stack:
    chip = stack.enter_context(open("/dev/gpiochip1", "rb", buffering=0))
    sda, scl = (OpenDrain(chip, n) for n in (2, 3))
    for pin in (sda, scl):
        stack.callback(os.close, pin.handle)
        stack.callback(pin.release)

    def settle():
        time.sleep(.001)
    def clock_high():
        scl.release()
        for i in range(100):
            settle()
            if scl.level():
                return
        raise RuntimeError("Clock did not rise (SDA=%s, SCL=%s)" % (sda.level(),scl.level()))
    def start():
        sda.release(); clock_high(); settle()
        if not sda.level(): raise RuntimeError("SDA stayed low before START")
        sda.low(); settle(); scl.low(); settle()
    def send(value):
        for shift in range(7,-1,-1):
            bit = (value >> shift) & 1
            (sda.release if bit else sda.low)()
            settle()
            clock_high()
            if sda.level() != bit:
                raise RuntimeError("SDA mismatched bit %d of %02x" % (shift,value))
            scl.low(); settle()
        sda.release(); settle(); clock_high()
        ack = not sda.level()
        scl.low(); settle()
        return ack
    def stop():
        scl.low(); sda.low(); settle(); clock_high(); settle(); sda.release(); settle()

    found = []
    for address in range(0x08, 0x78):
        try:
            start()
            if send(address << 1): found.append(address)
        finally: stop()
    print("Header addresses acknowledging:", [hex(address) for address in found])
