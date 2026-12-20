from pathlib import Path

parts = ['''<svg xmlns="http://www.w3.org/2000/svg" width="940" height="605" viewBox="0 0 940 605">
<rect width="940" height="605" fill="white"/>
<g font-family="Arial, sans-serif" fill="#18242b">
<text x="36" y="48" font-weight="bold" font-size="30">Six switches on a Raspberry Pi Pico 2</text>
<text x="36" y="81" font-size="19">Component side up · USB at the top · first seven holes on the left edge</text>
<rect x="589" y="151" width="307" height="395" rx="16" fill="#e6f2eb" stroke="#39725b" stroke-width="3"/>
<rect x="703" y="134" width="79" height="34" rx="5" fill="#d6dfe2" stroke="#5b6970" stroke-width="2"/>
<text x="742" y="157" font-size="17" text-anchor="middle">USB</text>
<text x="653" y="194" font-size="16" font-weight="bold">PIN</text>
<text x="749" y="194" font-size="16" font-weight="bold">SIGNAL</text>
<text x="36" y="174" font-weight="bold" font-size="19" fill="#745020">Shared ground</text>
<text x="288" y="174" font-weight="bold" font-size="19">Switches</text>
<path d="M98 223 V511" fill="none" stroke="#866128" stroke-width="4"/>
''']
rows = [(1,'GP0',1),(2,'GP1',2),(3,'GND',None),(4,'GP2',3),(5,'GP3',4),(6,'GP4',5),(7,'GP5',6)]
for pin, label, key in rows:
    y = 223 + (pin-1)*48
    if key is None:
        parts.append(f'<path d="M98 {y} H608" stroke="#866128" stroke-width="4"/>')
    else:
        parts.append(f'<path d="M98 {y} H300" stroke="#866128" stroke-width="4"/><path d="M357 {y} H608" stroke="#146786" stroke-width="4"/>')
        parts.append(f'<path d="M300 {y} l50 -15" stroke="#314955" stroke-width="4" fill="none"/>')
        for x in (300,357):
            parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="white" stroke="#314955" stroke-width="3"/>')
        parts.append(f'<text x="395" y="{y-9}" font-size="16" fill="#165671">Key {key}</text>')
    parts.append(f'<circle cx="98" cy="{y}" r="5" fill="#866128"/><circle cx="609" cy="{y}" r="7" fill="white" stroke="#6c725e" stroke-width="3"/><text x="663" y="{y+6}" font-size="20">{pin}</text><text x="749" y="{y+6}" font-weight="bold" font-size="20">{label}</text>')
parts.append('<text x="36" y="581" font-size="18">Each switch uses its two metal contacts. Either contact can be the ground side.</text></g></svg>')
Path("work/pico-six/wiring.svg").write_text("".join(parts))
