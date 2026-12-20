import ctypes as C
import fcntl
import hashlib
import mmap
import os
import re
import signal
import struct
from pathlib import Path

class Mode(C.Structure):
    _fields_ = [("clock", C.c_uint32)] + [(x, C.c_uint16) for x in
        ("width","hsync_start","hsync_end","htotal","hskew","height","vsync_start","vsync_end","vtotal","vscan")] + [
        ("vrefresh",C.c_uint32), ("flags",C.c_uint32), ("type",C.c_uint32), ("name",C.c_char*32)]
class Connector(C.Structure):
    _fields_ = [(x,C.c_uint32) for x in ("id","encoder","type","type_id","connection","mm_width","mm_height","subpixel","count_modes")] + [("modes",C.POINTER(Mode))]

def checked(value, action):
    if value < 0:
        raise OSError(C.get_errno(), action)
    return value

drm = C.CDLL("libdrm.so.2", use_errno=True)
drm.drmModeGetConnector.argtypes = [C.c_int,C.c_uint32]
drm.drmModeGetConnector.restype = C.POINTER(Connector)
panel, = Path("/sys/class/drm").glob("card*-SPI-1")
card = panel.name.split("-")[0]
assert (panel/"status").read_text().strip() == "connected"
assert (Path("/sys/class/drm")/card/"device"/"driver").resolve().name == "ili9486"
fd = os.open("/dev/dri/"+card,os.O_RDWR)
checked(drm.drmSetMaster(fd),"acquire LCD")
conn_id = C.c_uint32(int((panel/"connector_id").read_text()))
conn = drm.drmModeGetConnector(fd,conn_id)
assert conn and conn.contents.connection == 1
mode = next(m for m in conn.contents.modes[:conn.contents.count_modes] if (m.width,m.height)==(480,320))
state = Path("/sys/kernel/debug/dri/spi35.0/state")
crtc = int(re.search(r"^crtc\[(\d+)\]",state.read_text(),re.M)[1])
frame = Path("/tmp/up-cosmos.rgb565").read_bytes()
assert len(frame) == mode.width*mode.height*2
buf = bytearray(struct.pack("6IQ",mode.height,mode.width,16,0,0,0,0))
fcntl.ioctl(fd,0xc02064b2,buf)
_,_,_,_,handle,pitch,size = struct.unpack("6IQ",buf)
mapping = bytearray(struct.pack("IIQ",handle,0,0))
fcntl.ioctl(fd,0xc01064b3,mapping)
offset = struct.unpack("IIQ",mapping)[2]
pixels = mmap.mmap(fd,size,offset=offset)
for row in range(mode.height):
    pixels[row*pitch:row*pitch+mode.width*2]=frame[row*mode.width*2:(row+1)*mode.width*2]

channels = C.c_uint32*4
fb = C.c_uint32()
checked(drm.drmModeAddFB2(fd,mode.width,mode.height,int.from_bytes(b"RG16","little"),channels(handle),channels(pitch),channels(0),C.byref(fb),0),"register flower framebuffer")
checked(drm.drmModeSetCrtc(fd,crtc,fb,0,0,C.byref(conn_id),1,C.byref(mode)),"display flower")
assert f"fb={fb.value}\n" in state.read_text()
print(f"Flower displayed on {panel.name}, active framebuffer {fb.value}. SHA256 {hashlib.sha256(frame).hexdigest()}",flush=True)
signal.pause()
