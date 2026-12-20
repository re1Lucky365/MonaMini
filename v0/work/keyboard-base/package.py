from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
root=Path(__file__).resolve().parents[2]
kit=root/'outputs/Mona 3.5-inch retro case'
report=json.loads((root/'work/keyboard-base/checks/landscape/result.json').read_text())
printed={o['name'] for plate in report['sliced_plates'] for o in plate['objects']}
assert report['return_code']==0 and all(not p['warning_message'] for p in report['sliced_plates'])
assert printed=={p.name for p in kit.rglob('*.stl')}
for title, files in [('Print keyboard first',sorted((kit/'Keyboard base').glob('*.stl'))),
                     ('Complete 3.5-inch case STLs',sorted(kit.rglob('*.stl')))]:
    target=kit/(title+'.zip')
    with ZipFile(target,'w',ZIP_DEFLATED) as zipfile:
        for f in files: zipfile.write(f,f.relative_to(kit))
        guide=(kit/'Print and fit.txt').read_text()
        if title.startswith('Print keyboard'):
            guide=guide.split('\nMonitor and speaker')[0]+'\n\nVerified in CAD and Bambu Studio. Test your own switches and keycaps with the sample first.\n'
        zipfile.writestr('Print and fit.txt',guide)
    with ZipFile(target) as zipfile:
        assert zipfile.testzip() is None
        for f in files: assert zipfile.read(str(f.relative_to(kit)))==f.read_bytes()
    print(target.name,len(files),'STLs')
