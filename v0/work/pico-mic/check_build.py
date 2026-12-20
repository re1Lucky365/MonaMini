"""Check the assembled PIO (including the WS lead) and the compiled USB endpoints."""
from pathlib import Path
import sys,re,subprocess
out=Path(sys.argv[1])
p=[int(x,16) for x in re.findall(r'^\s+(0x[\da-f]+),', (out/'inmp441.pio.h').read_text(),re.M)]
pc=x=0
for frame in range(3):
    capture=[]
    for i in range(128):
        instr=p[pc]
        op=instr>>13
        pc=(pc+1)%len(p)
        assert (instr>>11)&3 == (i&1) + 2*(i>=64)
        if op==7:
            x=instr&31
        elif op==0:
            if x: pc=instr&31
            x=(x-1)&0xffffffff
        elif op==2:
            assert (instr&255)==1 and i&1
            capture.append(i//2)
        else: assert op==5
    assert capture==list(range(1,33)) and pc==0
print('PIO: 64 SCK per WS, MSB one cycle after WS falls, 32-bit left slot, wraps verified')
elf=out/'mona_keypad.elf'
subprocess.run(['arm-none-eabi-objcopy','-O','binary',elf,out/'test.bin'],check=True)
raw=(out/'test.bin').read_bytes()
symbols=subprocess.check_output(['arm-none-eabi-nm','-S',elf],text=True)
def sym(name):
    line=next(x for x in symbols.splitlines() if x.endswith(' '+name))
    return [int(y,16) for y in line.split()[:2]]
pos,n=sym('config')
b=raw[pos-0x10000000:pos-0x10000000+n]
assert len(b)==n==int.from_bytes(b[2:4],'little') and b[4]==4
eps={}; sizes={}; links={}
while b:
    assert 1<b[0]<=len(b)
    if b[1]==4: itf=b[2]
    if b[1]==5: eps[b[2]]=(itf,int.from_bytes(b[4:6],'little'))
    if b[1]==36 and b[2]==1 and itf in (2,3): links[itf]=(b[3],b[10])
    if b[1]==36 and b[2]==2 and itf in (2,3): sizes[itf]=b[5]
    b=b[b[0]:]
assert eps=={0x81:(0,8),2:(2,196),0x83:(2,3),0x84:(3,98)}
assert links=={2:(1,2),3:(6,1)} and sizes=={2:16,3:16}
assert sym('ring')[0]%4096==0 and sym('banks')[1]==1024
print('USB: HID keyboard, two-channel output plus feedback, mono capture. Dual amp buffers and aligned mic DMA OK.')
