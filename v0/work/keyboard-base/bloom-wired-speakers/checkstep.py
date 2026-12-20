from build123d import import_step
import os
from pathlib import Path
root=Path(os.environ['kit'])/'CAD'
for f in sorted(root.glob('*.step')):
    p=import_step(f)
    labels=[x.label for x in p.children]
    print(f.name, len(p.solids()), p.bounding_box().size,flush=True)
    if f.name.startswith(('00','02')):
        assert len(p.solids())==1 and p.is_valid
    else:
        print('assembly components',len(labels), [t for t in labels if 'carrier' in t.lower()])
        assert len(p.solids())==35
        assert all('spacer' not in t.lower() for t in labels)
        for title in ['M2.5 x 6 power corner','Flat elbow reference','Cable reference','Power plug reference']:
            assert title in labels,(title,labels)
        assert sum(t.startswith('M2.5 x 12') for t in labels)==3
        assert sum(t.startswith('Rear M3') for t in labels)==6
        print('Verified right-side power assembly')
