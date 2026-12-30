"""Position the three live instrument needles in the LHD cockpit."""

import math
import struct
import xml.etree.ElementTree as ET

import numpy as np
from helpers import vector

needlepath = "prebuild/meshes/trucks_arrows_trv_mod_scout_arrow_02"
# Local design plane in metres. The dial faces are tangent to this plane.
cx, cy, cz = 0.712, 1.2770, 0.37503
angle = math.atan(0.14)
width = 0.294
height = 0.104
normal = np.array([-math.cos(angle), math.sin(angle), 0])
vertical = np.array([math.sin(angle), math.cos(angle), 0])
uv = np.array([[0.998, 0.49], [0.002, 0.49], [0.002, 0.006], [0.998, 0.006]])


def point(dx=0.0, dy=0.0, above=0.0):
    return np.array([cx, cy, cz - dx]) + vertical * dy + normal * above


# Tick design follows Toyota Europe, 0 to 6 and 0 to 200. SnowRunner supplies normalized RPM.
dials = [
    ("rpm", -0.090, 0.001, 1, 125, 0.043),
    ("speed", 0.090, 0.001, 200, 125, 0.043),
    ("fuel", 0, -0.0215, 1, 71, 0.023),
]


def gauges(truck):
    cluster = ET.Element("Dashboard")
    for kind, x, y, top, ang, rad in dials:
        scale = rad / 0.018713
        ET.SubElement(
            cluster,
            "Gauge",
            Damping="0.7" if kind == "speed" else "0.9",
            Dir=vector(normal),
            InputRange="(0;%s)" % top,
            InputType=kind,
            Mesh="trucks/arrows/trv_mod_scout_arrow_02",
            Org=vector(point(x, y, 0.0013)),
            OutputAngles="(-%d;%d)" % (ang, ang),
            Scale=vector((scale, 0.94, scale)),
        )
    return ET.tostring(cluster, encoding="utf-8", xml_declaration=False)


def pointer(raw):
    from components import geometry, process

    def edit(s):
        v, t, idx = geometry(s)
        assert v[:, 0].max() > 0.018 and v[:, 0].max() < 0.019
        t[:] = [968 / 1024, 508 / 1024]
        # The game scales the instrument axes after rotating the pointer. The two
        # in-plane scale factors must match. Machine the hub as two true concentric
        # rings and narrow the needle in the actual mesh rather than in the XML.
        blade = ((v[:, 0] > 0.00339) & (v[:, 0] < 0.0035)) | (v[:, 0] > 0.01)
        cap = ~blade
        xy = v[cap][:, [0, 2]].astype(float)
        radii = np.linalg.norm(xy, axis=1)
        shape = np.where(radii > 0.004, 0.00182, np.where(radii > 0.001, 0.00139, 0.0))
        xy *= shape[:, None] / np.maximum(0.00001, radii[:, None])
        v[cap, 0] = xy[:, 0]
        v[cap, 2] = xy[:, 1]
        v[blade, 0] = np.where(v[blade, 0] < 0.004, 0.0011, 0.018713)
        v[blade, 2] = np.where(
            v[blade, 0] < 0.004, v[blade, 2] * 0.49, (v[blade, 2] + 0.000176) * 0.45
        )
        assert len(v) == 37 and np.isfinite(v).all()
        assert abs(np.ptp(v[cap, 2]) - np.ptp(v[cap, 0])) < 0.00001
        size = s["substart"] - 28
        struct.pack_into("<6f", s["b"], size, *v.min(0), *v.max(0))

    out = process(raw, edit)
    p = int.from_bytes(out[:4], "little")
    root = ET.fromstring(out[4 : 3 + p])
    mat = root.find("Material")
    mat.attrib.pop("NormalMap", None)
    mat.attrib.update(
        AlbedoMap="trucks/trvscreen__d_a.tga", EmissiveMap="trucks/trvscreen__em_d.tga"
    )
    h = ET.tostring(root, encoding="utf8", xml_declaration=False) + b"\n\0"
    return struct.pack("<I", len(h)) + h + out[4 + p :]
