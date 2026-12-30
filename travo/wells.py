"""Recessed wheel housings and local brake finishes, all dimensions in mm."""

import struct
import xml.etree.ElementTree as ET

import numpy as np
from components import geometry, process, stream
from details import directions, tail
from fitment import envelope
from glazing import string, texture
from helpers import pk


# Longitudinal offset from the axle, inside crown, flare return, outer edge.
# The front narrows towards the bumper. The rear sits under the load floor.
FRONT = (
    (-511, 654, 555, 847), (-484, 713, 630, 878), (-441, 781, 715, 894),
    (-384, 839, 785, 900), (-318, 885, 843, 906), (-245, 922, 889, 910),
    (-165, 947, 916, 912), (-80, 963, 926, 912), (0, 966, 926, 912),
    (76, 956, 919, 910), (151, 935, 902, 902), (221, 909, 887, 890),
    (285, 885, 867, 875), (351, 843, 825, 856), (410, 791, 767, 837),
    (459, 729, 696, 808), (500, 662, 620, 774),
)
REAR = (
    (-492, 630, 548, 837), (-467, 681, 603, 864), (-427, 731, 666, 877),
    (-377, 769, 740, 885), (-312, 803, 803, 892), (-251, 837, 855, 900),
    (-201, 904, 893, 904), (-154, 953, 912, 906), (-99, 981, 921, 907),
    (-42, 992, 924, 907), (12, 995, 925, 907), (80, 992, 923, 907),
    (145, 984, 919, 906), (201, 966, 911, 904), (253, 922, 894, 900),
    (307, 865, 855, 893), (368, 807, 786, 886), (422, 747, 703, 878),
    (466, 674, 610, 859), (492, 616, 544, 838),
)

# Albedo and metalness / roughness / ambient occlusion. Keep the red calliper
# visible through the spokes without using full sunlight for the recess.
FINISH = {
    "well": ((24, 26, 28, 254), (0, 224, 100, 254)),
    "rotor": ((138, 142, 144, 254), (218, 172, 136, 254)),
    "caliper": ((152, 26, 18, 254), (0, 164, 146, 254)),
}


def textures(donor):
    base = "prebuild/textures/pct/trucks_"
    for finish, colors in FINISH.items():
        for suffix, rgba in zip(("__d_a.pct", "__sh_d.pct"), colors):
            template = donor.read(base + "Glasss" + suffix)
            yield base + "trv_" + finish + suffix, texture(template, rgba)


def liner(front):
    """Sweep both returns from the chassis to the inside of the fender lips."""
    panels = []
    for side in (-1, 1):
        last = None
        for dx, high, edge, wide in FRONT if front else REAR:
            x = (1441.8575 if front else -1643.1425) + dx
            f = min(1.0, abs(dx) / 490)
            # Keep the centre clear of the steering links and leaf springs.
            if front:
                low = 748 - 215 * f * f
                inside = 452 + 30 * f
            else:
                low = 628 - 108 * f * f
                inside = 522
            shoulder = min(790, low + (high - low) * 0.54)
            cross = [
                (inside - 42, low + 22), (inside, low),
                (inside + 20, low + 10), (inside + 33, shoulder),
                (inside + 49, high - 38), (inside + 78, high - 10),
                (inside + 120, high), (wide - 96, high + (edge - high) * 0.28),
                (wide - 32, edge + 8), (wide, edge),
            ]
            row = []
            for z, y in cross:
                # Wrap the two inboard bed brackets. Fade out before the
                # shoulders of the tyre and keep the fender return unchanged.
                if not front:
                    z += 16 * max(0, min(1, (310 - abs(dx)) / 110)) * max(0, min(1, (660 - z) / 70))
                row.append([x, y, side * z])
            if last:
                for a, b, c, d in zip(last, row, row[1:], last[1:]):
                    panels.extend(((a, b, c), (a, c, d)) if side > 0 else
                                  ((a, c, b), (a, d, c)))
            last = row
    return np.array(panels, dtype=float) / 1000


def material(name, kind, normal=None):
    prefix = "trucks/trv_" + kind
    elem = ET.Element("Material", Name=name, AlbedoMap=prefix + "__d_a.tga",
                      ShadingMap=prefix + "__sh_d.tga", SnowUpIntensity="0.0")
    if normal:
        elem.set("NormalMap", normal)
    return ET.tostring(elem, encoding="utf-8")


def add_materials(data, *items):
    size = int.from_bytes(data[:4], "little")
    header = data[4 : 4 + size]
    assert header.count(b"</CombineXMesh>") == 1
    header = header.replace(b"</CombineXMesh>", b"".join(items) + b"</CombineXMesh>")
    ET.fromstring(header.rstrip(b"\0"))
    return pk("I", len(header)) + header + data[4 + size :]


def truck(data):
    """Change only the plastic shield and the front and rear brake batches."""
    touched = []

    def finish(s):
        if s["node"] == "GuardafangoPlastico.001":
            swap = {"Negro7": "TrvTub"}
        elif s["node"] in ("SSVJ", "SSVJ.001"):
            swap = {"GrisAluminioClaro": "TrvBrakeDiscMetal", "RojoPastillas": "TrvCaliperRed"}
        else:
            return
        start, stop = s["base"], s["matrixpos"]
        for src, dst in swap.items():
            a, b = string(src), string(dst)
            assert len(a) == len(b) and s["b"][start:stop].count(a) == 1
            k = s["b"].index(a, start, stop)
            s["b"][k : k + len(a)] = b
        touched.append(s["j"])

    out = process(data, finish)
    assert touched == [52, 83, 84]
    return add_materials(
        out, material("TrvTub", "well"),
        material("TrvBrakeDiscMetal", "rotor", "trucks/GrisAluminioClaro__n_d.tga"),
        material("TrvCaliperRed", "caliper", "trucks/RojoPastillas__n_d.tga"),
    )


def bed(data):
    """Append a static draw call to the factory bed. Retain all collision data."""
    triangles = liner(False)
    u = triangles[:, 1] - triangles[:, 0]
    normals = directions(np.cross(u, triangles[:, 2] - triangles[:, 0]))
    vertices = b"".join(
        pk("5f8B", *pt, *pt[:2], *normal, 255, *tangent, 0)
        for tri, normal, tangent in zip(triangles, normals, directions(u))
        for pt in tri
    )
    polys = len(triangles)
    points = 3 * polys
    registry, added, edits = [], {}, []
    start = None

    def extend(s):
        nonlocal start
        if s["node"] == "cdt_GuardaFangoTracero":
            start = s["b"].index(pk("III", 0, 0, 30), s["k"] + s["nv"] * s["stride"]) + 8
            return
        j, nv, nt = s["j"], s["nv"], s["nt"]
        registry.append((j, nv))
        if s["node"] != "ParachoquesTracero":
            return
        assert not s["bones"] and s["stride"] == 28 and nv + points < 65536
        assert list(stream(s)) == [(0, "Negro7", 0, nt, 0, nv)]
        b, k = s["b"], s["k"]
        counts = s["base"] + 76 + len(s["node"]) + 1
        names = counts + 8 + len(string(s["label"]))
        assert struct.unpack_from("<II", b, counts) == (nv, nt)
        assert struct.unpack_from("<III", b, names) == (1, 1, 0)
        struct.pack_into("<II", b, counts, nv + points, nt + polys)
        struct.pack_into("<II", b, names, 2, 2)
        struct.pack_into("<I", b, s["substart"] - 4, 2)
        v = np.vstack([s["verts"], triangles.reshape(-1, 3)])
        struct.pack_into("<6f", b, envelope(s), *v.min(0), *v.max(0))
        edits.extend([
            (s["matrixpos"] - 4, string("TrvTub")),
            (s["substart"] + 20, pk("5I", 1, nt, polys, nv, points)),
            (k + nv * 28, vertices),
            (k + nv * 28 + nt * 6, np.arange(nv, nv + points, dtype="<u2").tobytes()),
        ])
        added[j] = nv, points

    b = bytearray(process(data, extend))
    assert start and set(added) == {5}
    tail(b, registry, added, edits, start)
    for offset, chunk in sorted(edits, reverse=True):
        b[offset:offset] = chunk
    check = []

    def verify(s):
        if s["j"] == 5:
            assert list(stream(s))[-1][1] == "TrvTub"
            v, _, idx = geometry(s)
            assert int(idx.max()) + 1 == len(v)
            assert np.array_equal(v[idx[-polys:]], triangles.astype("<f4"))
        if s["j"] <= 30:
            check.append((s["j"], s["nv"]))

    assert process(b, verify) == b
    tail(b, check, {}, [], start + sum(len(buf) for at, buf in edits if at < start))
    return add_materials(bytes(b), material("TrvTub", "well"))
