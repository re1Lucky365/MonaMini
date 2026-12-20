"""USB host for the Mona 4-inch Waveshare bench test. Python 3 + pyserial."""
from pathlib import Path
import time, argparse
W=H=480
def flower():
    data=Path(__file__).with_name('cosmos.rgb565').read_bytes()
    if len(data)!=480*320*2: raise ValueError('Expected 480 × 320 RGB565 artwork')
    pad=data[:2]*(W*80)
    return pad + data + pad
def fnv(data):
    val=2166136261
    for b in data: val=((val^b)*16777619)&0xffffffff
    return val
def row_packet(y,row):
    if not 0<=y<H or len(row)!=2*W: raise ValueError('Bad row')
    return f'ROW {y} {fnv(row):08x}\n'.encode()+row
def response(dev,token,timeout=2):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        line=dev.readline().strip()
        if line.startswith(token):return line
        if line in (b'CRC',b'ERR',b'TIMEOUT'): raise RuntimeError(line.decode())
    raise RuntimeError('No reply to '+str(token)+'. Check the USB data cable and board firmware.')
def show(dev,frame):
    if len(frame)!=W*H*2: raise ValueError('Expected 480 × 480 RGB565')
    dev.write(b'ID\n')
    r=response(dev,b'MONA4 ').split()
    if len(r)!=4 or r[:3]!=[b'MONA4',b'480',b'480'] or r[3] not in (b'0',b'1'):
        raise RuntimeError('Wrong board reply, stopping')
    for y in range(H):
        dev.write(row_packet(y,frame[960*y:960*(y+1)]))
        if response(dev,b'ROW ')!=f'ROW {y}'.encode(): raise RuntimeError('Wrong row acknowledged')
    return r[3]==b'1'
def main():
    import serial
    from serial.tools.list_ports import comports
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('port',nargs='?',help='Serial port of the RP2350-Touch-LCD-4 only')
    args=p.parse_args()
    if not args.port:
        print('Choose the Waveshare USB serial device and pass its port as the only argument.')
        for port in comports():
            if port.vid is not None: print(port.device,port.description)
        return
    with serial.Serial(args.port,115200,timeout=.2,write_timeout=2) as dev:
        time.sleep(.5)
        dev.reset_input_buffer()
        active=show(dev,flower())
        print('480 rows acknowledged. Visually check the flower and orientation.')
        if not active: raise SystemExit('Touch chip did not respond.')
        print('Tap near each corner and the centre. Yellow dots should appear under your finger.')
        todo={'top left':(45,45),'top right':(435,45),'bottom left':(45,435),'bottom right':(435,435),'centre':(240,240)}
        t=time.monotonic()+60
        while todo and time.monotonic()<t:
            a=dev.readline().strip().split()
            if len(a)!=3 or a[0]!=b'TOUCH': continue
            x,y=map(int,a[1:])
            for k,(u,v) in list(todo.items()):
                if abs(x-u)<=48 and abs(y-v)<=48:
                    del todo[k]; print(k,x,y,flush=True)
        if todo:raise SystemExit('Missing touch zones: '+', '.join(todo))
        print('All five touch zones reached. Check the physical alignment before fitting the case.')
if __name__=='__main__':main()
