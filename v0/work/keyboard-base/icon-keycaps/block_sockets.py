"""Support the sleeve landing and the underside of the key face; the shallow MX bore bridges by itself."""
from pathlib import Path
import sys,json
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as E
import trimesh
b=Path(sys.argv[1])
source=b/'upright/Mona pink icon keycaps.3mf'
folder=b/'finished';folder.mkdir(exist_ok=True)
with ZipFile(source) as z:
    top=z.read('3D/3dmodel.model').decode()
    settings=E.fromstring(z.read('Metadata/model_settings.config'))
    updates={}
    for i,obj in enumerate(settings.findall('object'),1):
        path=f'3D/Objects/object_{i}.model'
        part_model=z.read(path).decode()
        for j,(width,bottom,label) in enumerate([(6.4,1.55,'Stem landing support'),(15.2,7.83,'Face underside support')]):
            vid=str(100+2*i+j)
            box=trimesh.creation.box(extents=[width,width,.42])
            box.apply_translation([0,0,bottom+.21-4.685])
            block=E.Element('object',{'id':vid,'p:UUID':str(uuid4()),'type':'model'})
            mesh=E.SubElement(block,'mesh');vs=E.SubElement(mesh,'vertices');ts=E.SubElement(mesh,'triangles')
            for x,y,h in box.vertices:E.SubElement(vs,'vertex',x=str(x),y=str(y),z=str(h))
            for a,c,d in box.faces:E.SubElement(ts,'triangle',v1=str(a),v2=str(c),v3=str(d))
            part_model=part_model.replace('</resources>',E.tostring(block,encoding='unicode')+'</resources>')
            start=top.index(f'<component p:path="/{path}"')
            stop=top.index('</components>',start)
            top=top[:stop]+f'<component p:path="/{path}" objectid="{vid}" p:UUID="{uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'+top[stop:]
            part=E.SubElement(obj,'part',id=vid,subtype='support_enforcer',uuid=str(uuid4()))
            E.SubElement(part,'metadata',key='name',value=label)
            E.SubElement(part,'metadata',key='matrix',value='1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1')
            E.SubElement(part,'mesh_stat',face_count='12',edges_fixed='0',degenerate_facets='0',
                         facets_removed='0',facets_reversed='0',backwards_edges='0')
        updates[path]=part_model
    conf=json.loads(z.read('Metadata/project_settings.config'));conf['support_type']='normal(manual)'
    updates['Metadata/project_settings.config']=json.dumps(conf)
    updates['3D/3dmodel.model']=top
    updates['Metadata/model_settings.config']=E.tostring(settings,encoding='utf-8',xml_declaration=True)
    with ZipFile(folder/'protected.3mf','w',ZIP_DEFLATED) as new:
        for name in z.namelist():
            if '.gcode' in name or name=='Metadata/slice_info.config': continue
            new.writestr(name,updates[name] if name in updates else z.read(name))
