"""Support exclusions for the front-up Classic Four 07 shell, in millimetres."""
import json
from math import hypot
from uuid import uuid4
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

# Keep these tall. Blocking just the slots still lets supports descend through
# the grille from overhangs above it. The centre stays open for the face and posts.
GUARDS = (
    ("Left speaker vents", (-68, -67.8, 5), (-54, 67.8, 91)),
    ("Right speaker vents", (54, -67.8, 5), (68, 67.8, 91)),
    ("Top vents", (-43, 61.5, 5), (43, 67, 91)),
)
IDENTITY = "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"
OBJECT = "3D/Objects/object_1.model"


def box(part_id, low, high):
    obj = ET.Element("object", {"id": part_id, "p:UUID": str(uuid4()), "type": "model"})
    mesh = ET.SubElement(obj, "mesh")
    vertices = ET.SubElement(mesh, "vertices")
    for i in range(8):
        xyz = [(high if i & (1 << axis) else low)[axis] for axis in range(3)]
        ET.SubElement(vertices, "vertex", **dict(zip("xyz", map(str, xyz))))
    faces = ET.SubElement(mesh, "triangles")
    for a, b, c, d in [(0,2,3,1), (4,5,7,6), (0,1,5,4), (2,6,7,3), (0,4,6,2), (1,3,7,5)]:
        for i, j, k in [(a,b,c), (c,d,a)]:
            ET.SubElement(faces, "triangle", v1=str(i), v2=str(j), v3=str(k))
    return ET.tostring(obj, encoding="unicode")


def protect(source, target, settings):
    """Add non-printing blocker parts to Bambu Studio's single-shell project."""
    with ZipFile(source) as project:
        model = project.read("3D/3dmodel.model").decode()
        parts = project.read(OBJECT).decode()
        config = ET.fromstring(project.read("Metadata/model_settings.config"))
        obj = config.find("object")
        if (model.count("</components>") != 1 or parts.count("</resources>") != 1
                or len(config.findall("object/part")) != 1
                or obj.find("part[@id='1'][@subtype='normal_part']") is None):
            raise ValueError("Expected a fresh Bambu Studio single-part export")
        # The component transform already carries the STL offset. Bambu adds it on export.
        obj.find("part/metadata[@key='matrix']").set("value", IDENTITY)
        for index, (name, low, high) in enumerate(GUARDS, 100):
            pid = str(index)
            part = ET.SubElement(obj, "part", id=pid, subtype="support_blocker", uuid=str(uuid4()))
            ET.SubElement(part, "metadata", key="name", value=name)
            ET.SubElement(part, "metadata", key="matrix", value=IDENTITY)
            ET.SubElement(part, "mesh_stat", face_count="12", edges_fixed="0", degenerate_facets="0",
                          facets_removed="0", facets_reversed="0", backwards_edges="0")
            component = (f'<component p:path="/{OBJECT}" objectid="{pid}" p:UUID="{uuid4()}" '
                         'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
            model = model.replace("</components>", component + "\n</components>")
            parts = parts.replace("</resources>", box(pid, low, high) + "\n</resources>")
        profile = json.loads(project.read("Metadata/project_settings.config"))
        profile["different_settings_to_system"][0] = ";".join(sorted(settings & profile.keys()))
        changes = {
            "3D/3dmodel.model": model,
            OBJECT: parts,
            "Metadata/model_settings.config": ET.tostring(config, encoding="utf-8", xml_declaration=True),
            "Metadata/project_settings.config": json.dumps(profile, indent=4),
        }
        with ZipFile(target, "w", ZIP_DEFLATED) as out:
            for name in project.namelist():
                if ".gcode" in name or name == "Metadata/slice_info.config":
                    continue
                out.writestr(name, changes[name] if name in changes else project.read(name))


def check_paths(layers):
    """Check the centred P2S plate with the segments from bloom-tilt/pathread.py."""
    face = 0.0
    for z, lines in layers.items():
        for x, y, u, v, feature, *_ in lines:
            if not feature.startswith("Support"):
                continue
            if 85.45 < z < 85.65 and feature == "Support interface":
                face += hypot(u - x, v - y)
            if not 5 <= z <= 49:
                continue
            # Padded bounds include the support line width and bridge ends.
            x, y, u, v = x - 128, y - 128, u - 128, v - 128
            side = max(y,v) > -31.5 and min(y,v) < 48 and max(abs(x),abs(u)) > 54.1
            roof = max(x,u) > -42 and min(x,u) < 42 and max(y,v) > 62
            if side or roof:
                raise ValueError(f"{feature} near grille at Z={z}, from {(x,y)} to {(u,v)}")
    if face < 9000:
        raise ValueError("Check front support and plate position before printing")
    print(f"Grilles clear. {face:.0f} mm of interface under front at Z 85.6.")
