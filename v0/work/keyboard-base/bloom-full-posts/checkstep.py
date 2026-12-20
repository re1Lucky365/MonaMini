from build123d import import_step
import os
from pathlib import Path
root=Path(os.environ['kit'])/'CAD'
for f in sorted(root.glob('*.step')):
    p=import_step(f)
    labels=[x.label for x in p.children]
    print(f.name, len(p.solids()), p.bounding_box().size,flush=True)
    if f.name.startswith('03'):
        assert len(p.solids())==1 and p.is_valid
    else:
        print('assembly components',len(labels), [t for t in labels if 'carrier' in t.lower()])
        assert len(p.solids())==33
        assert all('spacer' not in t.lower() for t in labels)
