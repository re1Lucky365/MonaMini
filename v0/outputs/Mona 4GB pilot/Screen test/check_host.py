from test_screen import show,flower,row_packet
import struct
class FakeLCD:
    def __init__(self): self.data=bytearray();self.row=0
    def write(self,b):
        if b==b'ID\n': self.response=b'MONA4 480 480 1\n';return
        cmd,row,crc_data=b.split(b' ',2)
        digest,binary=crc_data.split(b'\n',1)
        assert cmd==b'ROW' and len(binary)==960 and int(row)==self.row
        h=0x811c9dc5
        for c in binary:h=((h^c)*0x1000193)&0xffffffff
        assert int(digest,16)==h
        self.data.extend(binary);self.response=b'ROW '+row+b'\n';self.row+=1
    def readline(self):return self.response
f=flower(); assert len(f)==460800
for data in (f,bytes(range(256))*1800):
    p=FakeLCD();assert show(p,data);assert p.row==480 and p.data==data
for y,b in [(-1,bytes(960)),(480,bytes(960)),(0,b'')]:
    try: row_packet(y,b)
    except ValueError: continue
    raise AssertionError
print('Passed 2 simulated transfers and 3 invalid row checks')
