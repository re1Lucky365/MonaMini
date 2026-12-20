"""Mona A0. Coordinates in mm, as seen looking at the switches from above."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs/Mona 4GB PCB'
W, H = 92, 43
# Cut back the right front corner to pass the floor screw boss.
X_CUT, Y_CUT = 85.5, 34.75
PROFILE = [(0,0), (W,0), (W,Y_CUT), (X_CUT,Y_CUT), (X_CUT,H), (0,H)]
START_X, REAR = -42, 49.5
SWITCHES = ['Back', 'Up', 'Undo', 'Talk', 'Left', 'Down', 'Right', 'Send']
PADS = []  # component, pad, net, x, y, copper diameter, drill
PARTS = {}


def add(ref, pin, net, x, y, od=1.72, drill=1):
    PADS.append((ref, str(pin), net, round(x, 4), round(y, 4), od, drill))


def strip(ref, value, x, nets, pitch=2.54):
    PARTS[ref] = (value, x, 2.75, 'B')
    for i, net in enumerate(nets):
        add(ref, i+1, net, x+i*pitch, 2.75)


# Switch centres in the Classic Four deck frame. Pin assignments follow main.c.
fw = (ROOT/'work/pico-mic/main.c').read_text()
pins = [int(n) for n in re.search(r'pins\[switch_count\] = \{(.*?)\}', fw)[1].split(',')]
assert pins == [3,2,1,0,7,6,5,4]
assert 'pin_clk = 9, pin_dt = 10, pin_sw = 11' in fw
assert 'clock_pin[] = {12, 16}' in (ROOT/'work/pico-mic/usb-speaker/audio.c').read_text()
assert 'sck = 20, ws = 21, sd = 22' in (ROOT/'work/pico-mic/microphone.c').read_text()
for i, gp in enumerate(pins):
    x = -9.5 + (11 if i < 4 else 15) + (i%4-1.5)*22 - START_X
    y = REAR - (36.05 if i < 4 else 17)
    ref = f'SW{i+1}'
    PARTS[ref] = ('MX_'+SWITCHES[i], x, y, 'F')
    add(ref, 1, f'GP{gp}', x-3.81, y-2.54, 2.45, 1.5)
    add(ref, 2, 'GND', x+2.54, y-5.08, 2.45, 1.5)
    add(ref, '', '', x, y, 4.05, 4.05)
    for dx in (-5.08, 5.08):
        add(ref, '', '', x+dx, y, 1.8, 1.8)

# Underside module, components toward floor, USB toward dial.
PARTS['U1'] = ('Pico_2_bottom', 27.5, 23.61, 'B')
pico = [0,1,'GND',2,3,4,5,'GND',6,7,None,9,'GND',10,11,12,13,'GND',14,None,
        16,17,'GND',18,None,20,21,'GND',22,None,None,None,None,None,None,'3V3',None,'GND',None,None]
for i, signal in enumerate(pico):
    add('U1', i+1, (f'GP{signal}' if isinstance(signal, int) else signal or ''),
        27.5+2.54*min(i,39-i), 23.61 if i < 20 else 41.39, 1.68)

strip('J1', 'Dial_wires', 3, ['GND','3V3','GP11','GP10','GP9'])
strip('J2', 'Mic_wires', 19, ['3V3','GND','GP22','GP21','GP20','GND'])
strip('J3', 'AMP_ONLY_5V', 86, ['GND','AMP_5V'])
# MAX98357A modules. Pin 1 is Vin, on the RIGHT as viewed through the PCB from the switches.
for ref, x, gp in [('U2',51.5,12), ('U3',73.5,16)]:
    PARTS[ref] = ('MAX98357A_'+('L' if gp==12 else 'R'),x+7.62,2.75,'B')
    for i, net in enumerate(['AMP_5V','GND','','',f'GP{gp+2}',f'GP{gp}',f'GP{gp+1}']):
        add(ref, i+1, net, x+(3-i)*2.54, 2.75)
