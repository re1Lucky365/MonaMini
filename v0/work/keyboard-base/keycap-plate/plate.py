"""Place the eight cap meshes and the existing encoder grip on one P2S bed."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
import xml.etree.ElementTree as ET
import numpy as np
import trimesh

here=Path(__file__).resolve().parent
root=here.parents[2]
cfg=here.parent/'checks'/'landscape'
pink='#F39BB7'
for name,changes in {
    'filament':{'filament_colour':[pink],'default_filament_colour':[pink]},
    'process':{'curr_bed_type':'Textured PEI Plate','enable_support':'0','brim_type':'no_brim','print_sequence':'by layer'},
}.items():
    data=json.loads((cfg/(name+'.json')).read_text())
    data.update(changes)
    (here/(name+'.json')).write_text(json.dumps(data,indent=2))
ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
model=ET.Element('model',xmlns=ns,unit='millimeter')
resources=ET.SubElement(model,'resources')
build=ET.SubElement(model,'build')
parts=sorted((here/'parts').glob('*.stl'))
assert len(parts)==8
parts.append(root/'outputs/Mona 3.5-inch retro case/KY-040 volume control/03 Orange volume knob.stl')
names=[p.stem[3:] for p in parts[:-1]]+['Knob cover']
for i,(path,name) in enumerate(zip(parts,names,strict=True)):
    mesh=trimesh.load_mesh(path)
    assert mesh.is_volume and abs(mesh.bounds[0,2])<.02
    obj=ET.SubElement(resources,'object',id=str(i+1),name=name,type='model')
    shape=ET.SubElement(obj,'mesh')
    vertices=ET.SubElement(shape,'vertices')
    for x,y,z in mesh.vertices:
        ET.SubElement(vertices,'vertex',x=f'{x:.6f}',y=f'{y:.6f}',z=f'{z:.6f}')
    triangles=ET.SubElement(shape,'triangles')
    for a,b,c in mesh.faces:
        ET.SubElement(triangles,'triangle',v1=str(a),v2=str(b),v3=str(c))
    x,y=(82+i%4*23.,(140.,116.)[i//4]) if i<8 else (176.,128.)
    ET.SubElement(build,'item',objectid=str(i+1),transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')
with ZipFile(here/'layout.3mf','w',ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr('3D/3dmodel.model',ET.tostring(model,encoding='utf-8',xml_declaration=True))
print('Placed 8 engraved MX caps and the KY-040 knob cover.',flush=True)
