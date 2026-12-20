"""Set up a new scratch directory with the matched carrier and speaker frame."""
from pathlib import Path
import shutil
import sys
base = Path(__file__).resolve().parents[1]
assets = base / 'bloom-rear-power' / 'assets'
scratch = Path(sys.argv[1]).resolve()
for name in ('render', 'data', 'qa/02'):
    (scratch / name).mkdir(exist_ok=True, parents=True)
for part in ('badge','carrier','frame','ring','speaker','threadC'):
    shutil.copy2(assets / (part + '.brep'), scratch / 'data')
shutil.copy2(assets / 'process.json', scratch / 'qa/02')
caps = base.parents[1] / 'outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Reuse - original case/Keycaps'
meshes = list(caps.glob('*.stl'))
assert len(meshes) == 8
for cap in meshes:
    shutil.copy2(cap, scratch / 'render')
from build123d import import_step,export_brep
step=caps.parents[1]/'Rear power'/'CAD'/'04B Daisies - outside up - 3mm holes.step'
export_brep(import_step(step),scratch/'data/panel.brep')
