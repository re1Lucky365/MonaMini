#!/usr/bin/python3
"""On-screen tester for the eight Mona Pico USB keys and the ILI9486 LCD."""
import errno
import fcntl
import os
from pathlib import Path
import select
import signal
import time
from zipfile import ZipFile
from evdev import InputDevice, ecodes as ev

NAMES = ('BACK','UP','UNDO','TALK','LEFT','DOWN','RIGHT','SEND')
KEYS = {getattr(ev,f'KEY_{i+1}'):i for i in range(8)}
STRIDE = 960
SIZE = 320 * STRIDE

class View:
    def __init__(self):
        with ZipFile(Path(__file__).with_name('art.zip')) as z:
            self.art = {name:z.read(name) for name in z.namelist()}
        self.seen = set()
        self.held = set()
        self.last = None
        self.connected = False
        self.chord_start = None

    def key(self,code,value):
        if code not in KEYS or value not in (0,1):
            return False
        index=KEYS[code]
        if value:
            self.held.add(index)
            self.seen.add(index)
            self.last=index
            print(f'KEY {index+1} {NAMES[index]} | {len(self.seen)}/8',flush=True)
        else:
            self.held.discard(index)
        if {0,7}.issubset(self.held):
            if self.chord_start is None:
                self.chord_start=time.monotonic()
        else:
            self.chord_start=None
        return True

    def frame(self):
        data=bytearray(self.art['base'])
        def paste(name,x,y,w,h):
            layer=self.art[name]
            assert len(layer)==w*h*2
            for row in range(h):
                dst=(y+row)*STRIDE+2*x
                data[dst:dst+2*w]=layer[2*w*row:2*w*(row+1)]
        status='waiting' if not self.connected else 'ready'
        if self.connected and self.last is not None:
            status=('done' if len(self.seen)==8 else '')+NAMES[self.last]
        paste('status'+status,16,51,448,75)
        paste(f'count{len(self.seen)}',357,9,106,34)
        for i in range(8):
            style='held' if i in self.held else 'seen' if i in self.seen else 'idle'
            paste(f'k{i}{style}',16+i%4*114,141+i//4*72,106,60)
        return data

def find_pico():
    for path in Path('/dev/input/by-id').glob('usb-Mona_Pico_2_Keypad_*-event-kbd'):
        try:
            dev=InputDevice(str(path))
            if ((dev.info.vendor,dev.info.product)==(0xcafe,0x4004)
                    and set(KEYS).issubset(dev.capabilities().get(ev.EV_KEY,[]))):
                return dev
            dev.close()
        except FileNotFoundError:
            continue
    return None

def lcd_path():
    for p in Path('/sys/class/graphics').glob('fb[0-9]*'):
        if (p/'name').read_text().strip()=='ili9486drmfb':
            if [(p/k).read_text().strip() for k in ('virtual_size','bits_per_pixel','stride')] != ['480,320','16','960']:
                raise RuntimeError('Unexpected LCD format')
            return Path('/dev')/p.name
    raise RuntimeError('ILI9486 LCD unavailable')

def display(fd,data):
    if len(data)!=SIZE or os.pwrite(fd,data,0)!=SIZE:
        raise RuntimeError('Incomplete LCD frame')

def stop(*args):
    raise SystemExit(0)

def main():
    view=View()
    signal.signal(signal.SIGTERM,stop)
    with lcd_path().open('r+b',buffering=0) as fb:
        save=os.pread(fb.fileno(),SIZE,0)
        if len(save)!=SIZE:
            raise RuntimeError('Could not save current LCD image')
        dev=None
        try:
            try:
                fcntl.ioctl(fb,0x4611,0)
            except PermissionError:
                pass
            display(fb.fileno(),view.frame())
            while True:
                if dev is None:
                    dev=find_pico()
                    if dev is None:
                        time.sleep(.45)
                        continue
                    dev.grab()  # Scope the test to this keypad and release it on exit.
                    view.connected=True
                    view.held={KEYS[c] for c in dev.active_keys() if c in KEYS}
                    display(fb.fileno(),view.frame())
                    print('READY | Pico connected',flush=True)
                try:
                    ready,_,_=select.select([dev],[],[],.15)
                    if ready:
                        dirty=False
                        for event in dev.read():
                            if event.type==ev.EV_KEY:
                                dirty=view.key(event.code,event.value) or dirty
                            elif event.type==ev.EV_SYN and event.code==ev.SYN_DROPPED:
                                view.held={KEYS[c] for c in dev.active_keys() if c in KEYS}
                                view.chord_start=None
                                dirty=True
                        if dirty:
                            display(fb.fileno(),view.frame())
                    if view.chord_start is not None and time.monotonic()-view.chord_start>=2:
                        break
                except OSError as exc:
                    if exc.errno not in (errno.ENODEV,errno.ENXIO,errno.EIO):
                        raise
                    dev.close()
                    dev=None
                    view.connected=False
                    view.held.clear()
                    view.chord_start=None
                    display(fb.fileno(),view.frame())
                    print('Waiting for keypad reconnect',flush=True)
        finally:
            if dev:
                dev.close()
            display(fb.fileno(),save)

if __name__=='__main__':
    main()
