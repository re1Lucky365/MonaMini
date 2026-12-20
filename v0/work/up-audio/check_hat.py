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
    def raise_clk():
        scl.release()
        for _ in range(40):
            if scl.level(): return
            time.sleep(0.0001)
        raise RuntimeError("Clock stayed low after release")
    print("Idle levels SDA, SCL:", sda.level(), scl.level(), flush=True)
    if not (sda.level() and scl.level()):
        raise SystemExit("Control bus not idle")
    try:
        sda.low()
        if sda.level() != 0:
            raise SystemExit("Data line did not pull low")
        scl.low()
        for bit in (0,0,1,1,0,1,0,0):  # seven-bit address 0x1a followed by write
            (sda.release if bit else sda.low)()
            raise_clk()
            if sda.level() != bit:
                raise RuntimeError("Transmitted address bit did not match sensed level")
            scl.low()
        sda.release()
        raise_clk()
        print("WM8960 address acknowledgement:", "YES" if not sda.level() else "NO", flush=True)
    finally:
        scl.low()
        sda.low()
        raise_clk()
        sda.release()
