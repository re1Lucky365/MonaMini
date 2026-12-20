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


def delay_levels(pin):
    result = [pin.level()]
    for seconds in (0.001, 0.01, 0.1):
        time.sleep(seconds)
        result.append(pin.level())
    return result

with ExitStack() as stack:
    chip = stack.enter_context(open("/dev/gpiochip1","rb",buffering=0))
    for pin_number in (2,3):
        pin = OpenDrain(chip, pin_number)
        try:
            print("BCM",pin_number,"idle",delay_levels(pin),flush=True)
            pin.low()
            time.sleep(.002)
            pin.release()
            print("After normal release:",delay_levels(pin),flush=True)
            try:
                fcntl.ioctl(pin.handle,0xc110b40d, struct.pack("Q264x",4 | (1 << 8)))
                print("After input pull-up request:", delay_levels(pin),flush=True)
            except OSError as e:
                print("Pull-up configuration:", e.strerror,flush=True)
        finally:
            pin.release()
            os.close(pin.handle)
