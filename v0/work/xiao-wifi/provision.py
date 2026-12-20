import getpass, re, sys, time
import serial
from serial.tools import list_ports
ports = [p for p in list_ports.comports() if (p.vid,p.pid)==(0x2886,0x0056)]
if len(ports)!=1:
    print('Provisioning interface unavailable.',[(p.device,p.product) for p in list_ports.comports() if p.vid in (0x303a,0x2886)])
    sys.exit(2)
with serial.Serial(ports[0].device,115200,timeout=1,write_timeout=3) as s:
    s.dtr=True
    time.sleep(.4)
    s.reset_input_buffer()
    def status():
        for _ in range(4):
            s.write(b'STATUS\n')
            for _ in range(2):
                reply=s.readline().strip()
                if re.fullmatch(rb'XIAO-WIFI configured=[01] associated=[01] reason=\d+ radio=\d+ mac=[A-Fa-f0-9]{12}',reply): return reply
        raise RuntimeError('Adapter control status unavailable')
    st=status()
    print(st.split(b' mac=')[0].decode(),flush=True)
    if 'join' not in sys.argv: sys.exit(0)
    if b'configured=0' in st or 'replace' in sys.argv:
        password = getpass.getpass('Wi-Fi password for the configured SSID: ').encode()
        if not (8<=len(password)<=64): raise RuntimeError('Saved network credential length is not valid.')
        s.write(b'JOIN '+password.hex().encode()+b'\n'); s.flush()
        del password
        response=s.readline().strip()
        if response!=b'CONFIGURED': raise RuntimeError('Adapter did not acknowledge provisioning.')
    for _ in range(18):
        st=status()
        if b'associated=1' in st:
            print('Confirmed association with YOUR_WIFI_SSID.',st.split(b' mac=')[0].decode());break
        time.sleep(2)
    else:
        print('Wireless association not established.',st.split(b' mac=')[0].decode());sys.exit(4)
