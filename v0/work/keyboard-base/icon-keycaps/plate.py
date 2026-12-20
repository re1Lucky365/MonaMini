"""Build editable P2S plates in physical keyboard order and a single pink PLA profile."""
from pathlib import Path
import sys,math,json,shutil
import xml.etree.ElementTree as E
from zipfile import ZipFile,ZIP_DEFLATED
import trimesh,numpy as np
from trimesh.transformations import rotation_matrix
source=Path(__file__).resolve().parents[1]
b=Path(sys.argv[1])
app=Path('/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/process')
name='0.12mm High Quality @BBL P2S'
def resolve(label):
    d=json.loads((app/(label+'.json')).read_bytes())
    base=resolve(d['inherits']) if 'inherits' in d else {}
    base.update(d);base.pop('inherits',None)
    return base
proc=resolve(name)
proc.update({'curr_bed_type':'Textured PEI Plate','enable_support':'1','support_type':'normal(auto)',
             'support_style':'snug','support_on_build_plate_only':'1','bridge_no_support':'1',
             'support_top_z_distance':'0.20','support_object_xy_distance':'0.40',
             'support_interface_top_layers':'2','support_interface_spacing':'0.45',
             'top_surface_pattern':'monotonicline','top_surface_speed':['45']*3,
             'ironing_type':'no ironing','print_sequence':'by layer','brim_type':'outer_only',
             'brim_width':'3','brim_object_gap':'0.12'})
(b/'process.json').write_text(json.dumps(proc,indent=2))
shutil.copyfile(source/'checks/left-knob-m3/Pink D knob/machine.json',b/'machine.json')
shutil.copyfile(source/'keycap-plate/filament.json',b/'filament.json')
assert json.loads((b/'filament.json').read_bytes())['filament_colour']==['#F39BB7']
for variant,angle in [('upright',0),('diagonal',30)]:
    model=E.Element('model',xmlns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',unit='millimeter')
    resources=E.SubElement(model,'resources');build=E.SubElement(model,'build')
    paths=sorted((b/'models').glob('*.stl')); assert len(paths)==8
    for i,path in enumerate(paths):
        mesh=trimesh.load_mesh(path)
        mesh.apply_transform(rotation_matrix(math.radians(angle),[1,0,0]))
        mesh.apply_translation([0,0,-mesh.bounds[0,2]])
        obj=E.SubElement(resources,'object',id=str(i+1),name=path.stem[3:],type='model')
        shape=E.SubElement(obj,'mesh');verts=E.SubElement(shape,'vertices');faces=E.SubElement(shape,'triangles')
        for x,y,z in mesh.vertices: E.SubElement(verts,'vertex',x=f'{x:.6f}',y=f'{y:.6f}',z=f'{z:.6f}')
        for a,b1,c in mesh.faces: E.SubElement(faces,'triangle',v1=str(a),v2=str(b1),v3=str(c))
        x,y=86+i%4*28,(143,114)[i//4]
        E.SubElement(build,'item',objectid=str(i+1),transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')
    with ZipFile(b/variant/'layout.3mf','w',ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',E.tostring(model,encoding='utf-8',xml_declaration=True))
