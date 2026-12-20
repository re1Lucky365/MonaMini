from ctypes import addressof, create_string_buffer
from fcntl import ioctl
from pathlib import Path
from struct import pack
from time import sleep

bus = Path("/sys/class/spi_master/spi35")
assert (bus / "spi35.0" / "modalias").read_text().strip() == "spi:ili9486"
assert not (bus/"spi35.1").exists()
(bus/"new_device").write_text("spidev 1 100000 0\n")
try:
    for _ in range(25):
        if Path("/dev/spidev35.1").exists(): break
        sleep(.1)
    with open("/dev/spidev35.1","rb+",buffering=0) as device:
        def sample(command):
            tx = create_string_buffer(bytes((command,0,0)))
            rx = create_string_buffer(3)
            ioctl(device,0x40206b00,pack("=QQIIHBBBBBB",addressof(tx),addressof(rx),3,100000,0,8,0,0,0,0,0))
            return rx.raw.hex()
        for name,command in (("idle",0),("temperature",0x87),("battery",0xa7),("aux",0xe7),("Y",0x90),("Z1",0xb0),("Z2",0xc0),("X",0xd0)):
            print(name, [sample(command) for _ in range(4)])
        sample(0x90)
finally:
    (bus/"delete_device").write_text("1\n")
