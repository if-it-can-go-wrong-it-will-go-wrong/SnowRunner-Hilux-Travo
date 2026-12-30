"""Separate inward glass from the standard exterior pass on the LHD Travo."""

import re
import struct

import numpy as np
from components import geometry, process, split, stream
from helpers import pk

GLASS = "trucks/trv_window"
GLAZING = (("__d_a", (66, 78, 82, 74)), ("__sh_d", (0, 46, 254, 254)))


def texture(template, color):
    """Encode solid, even-valued RGBA in a BC7 mode 6 block at every mip."""
    assert len(template) == 1398286 and template[6:10] == b"TCIP"
    assert all(0 <= c <= 254 and c % 2 == 0 for c in color)
    block = 1 << 6
    for channel, component in enumerate(color):
        block |= (component // 2) * 129 << (7 + 14 * channel)
    return template[:152] + block.to_bytes(16, "little") * 87383 + template[-6:]


def textures(donor):
    prefix = "prebuild/textures/pct/trucks_"
    for suffix, color in GLAZING:
        template = donor.read(prefix + "Glasss" + suffix + ".pct")
        yield prefix + "trv_window" + suffix + ".pct", texture(template, color)


def view(data):
    for suffix, _ in GLAZING:
        src = ("trucks/mod_scout_glass" + suffix + ".tga").encode()
        assert data.count(src) == 1
        data = data.replace(src, (GLASS + suffix + ".tga").encode())
    return data


def materials(header):
    """Use a dielectric surface with the same maps as the cockpit camera."""
    old = re.findall(rb'<Material [^>]*Name="Glasss"[^>]*/>', header)
    assert len(old) == 1
    new = (
        '<Material Name="Glasss" Blending="alpha" DOFOrder="DistanceBased" '
        'AlbedoMap="trucks/trv_window__d_a.tga" ShadingMap="trucks/trv_window__sh_d.tga" '
        'FresnelReflectance="0.05" ReflectivityMultiplier="1.0" SnowUpIntensity="0.0" '
        'SnowifyNoiseIntensity="40.0" SnowifyNoiseIntensityShift="0.04" '
        'SnowifyNoiseTilingMult="3.0" />'
    )
    header = header.replace(old[0], new.encode())
    # The donor has an unused example material with missing texture names.
    header, count = re.subn(
        rb'<Material [^>]*Name="mod_scout_glass_mat"[^>]*/>', b"", header
    )
    assert count == 1
    return header


def inward(verts, triangles):
    """Classify eight connected window shells by orientation, keeping edge bevels outside."""
    groups = [g for g in split(verts, triangles) if len(g) >= 200]
    assert len(groups) == 8
    directions = np.zeros_like(verts, dtype=np.float64)
    for group in groups:
        points = verts[group]
        if np.ptp(points[:, 2]) > 1:
            axis = [-1, 0, 0] if points[:, 0].mean() < 0 else [0.564, 0.826, 0]
        else:
            axis = [0, 0, np.sign(points[:, 2].mean())]
        directions[group] = axis
    p = verts[triangles].astype(np.float64)
    cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    axis = directions[triangles[:, 0]]
    assert (np.linalg.norm(axis, axis=1) > 0.99).all()
    score = np.sum(cross * axis, axis=1)
    return score < -0.4 * np.linalg.norm(cross, axis=1)


def string(s):
    buf = s.encode("ascii") + b"\0"
    return pk("I", len(buf)) + buf


def windshield(s, faces, bone):
    """Use the truck's own cabin-side vertices, UVs, winding, normals and chassis binding."""
    b = s["b"]
    indices, remap = np.unique(faces.ravel(), return_inverse=True)
    raw = np.frombuffer(b, "u1", count=44 * s["nv"], offset=s["k"]).reshape(-1, 44)
    data = raw[indices].copy()
    assert np.all(data[:, 28:36] == [255, 0, 0, 0, 0, 0, 0, 0])
    nv, nt = len(indices), len(faces)
    xyz = s["verts"][indices]
    link = s["matrixpos"] + 64 * bone
    out = bytearray(pk("4h", 0, 111, 0, 0) + string("_windshield"))
    out.extend(np.eye(4, dtype="<f4").tobytes())
    out.extend(pk("II", nv, nt) + string("mesh__windshield"))
    out.extend(pk("III", 1, 1, 0) + string("Glasss") + pk("I", 1))
    out.extend(b[link : link + 64])
    out.extend(pk("III", 1, 1, 1) + pk("6I", 0, 0, nt, 0, nv, 0))
    out.extend(pk("H", s["refs"][bone]) + pk("6f", *xyz.min(0), *xyz.max(0)))
    out.extend(pk("6I", 1, 0, 0, nt, 0, nv))
    out.extend(pk("I", len(s["fields"])))
    for field in s["fields"]:
        out.extend(pk("4H", *field))
    out.extend(pk("II", 255, 17) + data.tobytes() + remap.astype("<u2").tobytes())
    out.extend(pk("I", 96))
    damage = pk("ffII", 1.0, 1.0, 1, nv)
    damage += np.arange(nv, dtype="<u4").tobytes() + bytes([128]) * nv + b"\0"
    return out, damage


def convert(data):
    """Preserve all old node IDs, including the 96 original deformation tables."""
    assert b"_windshield\0" not in data and data.count(b"mod_scout_glass_mat") == 1
    header_size = struct.unpack_from("<I", data)[0]
    assert struct.unpack_from("<II", data, 4 + header_size) == (20180835, 111)
    edits = []
    tail = data.index(b"ShaftL_In\0") - 12
    assert struct.unpack_from("<II", data, tail) == (0, 4)
    assert struct.unpack_from("<I", data, tail + 386)[0] == 96
    chassis = data.index(b"BoneChassis_cdt\0") - 12
    assert struct.unpack_from("<hh", data, chassis + 2) == (14, 95)
    edits.append((chassis + 4, 2, pk("H", 96)))
    edits.append((8 + header_size, 4, pk("I", 112)))
    edits.append((tail + 386, 4, pk("I", 97)))

    def separate(s):
        if s["node"] != "Glass":
            return
        assert s["stride"] == 44 and s["nv"] == 3213 and s["nt"] == 2727
        first, second = list(stream(s))
        assert first == (0, "Glasss", 0, 2676, 0, 3152)
        assert second == (1, "VidrioNarangita", 2676, 51, 3152, 61)
        assert s["nums"] == [1, 1] and s["refs"][2] == 14
        assert struct.unpack_from("<I", data, s["substart"] + 20)[0] == 2
        verts, _, triangles = geometry(s)
        panes = triangles[:2676]
        inner = inward(verts, panes)
        assert 1100 < inner.sum() < 1300
        new, damage = windshield(s, panes[inner], 2)
        edits.extend([(tail, 0, new), (len(data), 0, damage)])
        # Keep the original vertex slots and damage partition. Only the faces
        # of the cabin-side pass leave this draw call. Preserve turn indicators.
        kept = panes[~inner]
        n = len(kept)
        start = s["substart"]
        header = s["base"] + 12 + len("Glass") + 1 + 64
        for offset, old, updated in (
            (header + 4, 2727, n + 51),
            (start + 8, 2676, n),
            (start + 28, 2676, n),
            (start + 100, 2727, n + 51),
        ):
            assert struct.unpack_from("<I", data, offset)[0] == old
            edits.append((offset, 4, pk("I", updated)))
        idx = s["k"] + s["nv"] * 44
        edits.append((idx, panes.nbytes, kept.astype("<u2").tobytes()))

    process(data, separate)
    assert len(edits) == 10
    header = materials(data[4 : 4 + header_size])
    edits.append((0, header_size + 4, pk("I", len(header)) + header))
    result = bytearray(data)
    for offset, previous, buf in sorted(edits, reverse=True):
        result[offset : offset + previous] = buf
    return bytes(result)
