"""Repair the original rendered cabin surfaces without introducing new rig nodes."""

import struct

import numpy as np
from components import geometry, process, split, stream
from fitment import envelope
from helpers import pk
from trim import prism, unit


def directions(d):
    return (
        np.rint(128 + 127 * d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-10))
        .clip(1, 255)
        .astype("u1")
    )


def handles(s):
    v, uv, idx = geometry(s)
    groups = {min(group): group for group in split(v, idx)}
    shading = np.ndarray((s["nv"], 8), "u1", buffer=s["b"], offset=s["k"] + 20, strides=(44, 1))
    # Each grip is a single smooth sweep including the two flared mounting pads.
    # Both ends terminate behind the pillar trim, rather than hanging in empty space.
    for sg, wanted, steps, around in [
        (1, [3342, 3357, 3402], 15, 12),
        (-1, [3234, 3237, 3258], 13, 13),
    ]:
        free = np.concatenate([groups[g] for g in wanted])
        mask = np.isin(idx, free)
        assert (mask.any(1) == mask.all(1)).all()
        faces = np.where(mask[:, 0])[0]
        ctrl = (
            np.array(
                [
                    [493, 1574, 608, 20],
                    [492, 1574, 586, 20.0],
                    [491, 1574, 575, 19],
                    [490, 1574, 573, 16.75],
                    [489, 1573, 562, 15.2],
                    [490, 1570, 553, 14.4],
                    [494, 1564, 546, 14.0],
                    [501, 1558, 543, 13.4],
                    [514, 1549, 544, 13.45],
                    [540, 1532, 548, 13.95],
                    [568, 1514, 553, 14.15],
                    [595, 1496, 559, 13.75],
                    [611, 1486, 563, 13.65],
                    [620, 1480, 569, 14.5],
                    [625, 1477, 578, 15.5],
                    [627, 1476, 591, 16.5],
                    [628, 1476, 599, 17],
                    [628, 1476, 600, 20],
                    [629, 1476, 610, 21],
                    [631, 1476, 646, 21],
                ],
                float,
            )
            * 0.001
        )
        ctrl[:, 2] *= sg
        stations = (
            [0, 2, 3, 4, 5, 6, 7, 9, 11, 12, 13, 14, 15, 16, 17, 19]
            if sg == 1
            else [0, 2, 3, 4, 5, 6, 7, 11, 12, 13, 14, 16, 17, 19]
        )
        pts = ctrl[stations]
        assert pts.shape == (steps + 1, 4)
        p = []
        nn = []
        tt = []
        f = []
        for i, q in enumerate(pts):
            c = q[:3]
            p0 = pts[max(0, i - 1), :3]
            p1 = pts[min(i + 1, steps), :3]
            t = unit((unit(c - p0) if i else 0) + (unit(p1 - c) if i < steps else 0))
            up = np.array([0.56, 0.84, 0.0])
            u = unit(up - t * np.dot(up, t))
            w = np.cross(t, u)
            slope = (pts[min(i + 1, steps), 3] - pts[max(i - 1, 0), 3]) / np.linalg.norm(p1 - p0)
            for j in range(around):
                a = j * np.pi * 2 / around
                normal = u * np.cos(a) + w * np.sin(a)
                p.append(c + normal * q[3])
                nn.append(unit(normal - np.clip(slope, -0.42, 0.42) * t))
                tt.append(np.cross(t, normal))
                if i < steps:
                    a = i * around + j
                    b = i * around + (j + 1) % around
                    f.extend([(a, b, a + around), (a + around, b, b + around)])
        if sg == -1:
            k = len(p)
            p.append(pts[0, :3])
            nn.append([0.0, 0.0, -1.0])
            tt.append([1.0, 0.0, 0.0])
            f.extend([(k, (j + 1) % around, j) for j in range(around)])
        assert len(f) == len(faces) and len(p) <= len(free)
        # Re-use vertices at UV/normal splits. Every original slot remains referenced.
        indices = np.array(f, dtype=int).reshape(-1)
        refs = list(range(len(p)))
        used = set()
        for i, n in enumerate(indices):
            if n in used and len(refs) < len(free):
                indices[i] = len(refs)
                refs.append(n)
            used.add(n)
        assert len(refs) == len(free)
        idx[faces] = free[indices.reshape(-1, 3)]
        v[free] = np.array(p)[refs]
        uv[free] = (0.52, 0.39)
        shading[free, :3] = directions(np.array(nn)[refs])
        shading[free, 4:7] = directions(np.array(tt)[refs])
        assert np.min(np.linalg.norm(v[idx[faces, 1]] - v[idx[faces, 0]], axis=1)) > 0.0005


def tail(b, registry, added, patches, start=None):
    # Damage metadata is per mesh, with a full partition of the vertex indices.
    k = b.index(b"ShaftL_In\0") - 12 + 386 if start is None else start
    assert struct.unpack_from("<I", b, k)[0] == len(registry) == (96 if start is None else 30)
    k += 4
    for j, n in registry:
        count = struct.unpack_from("<I", b, k + 8)[0]
        k += 12
        if j in added:
            offset, amount = added[j]
            struct.pack_into("<I", b, k - 4, count + 1)
        seen = []
        for _ in range(count):
            size = struct.unpack_from("<I", b, k)[0]
            k += 4
            ix = np.frombuffer(b, dtype="<u4", count=size, offset=k)
            k += 4 * size
            if j in added:
                seen.append(ix.copy())
                ix[ix >= offset] += amount
        if j in added:
            assert np.array_equal(np.sort(np.concatenate(seen)), np.arange(n))
            patches.append(
                (k, pk("I", amount) + np.arange(offset, offset + amount, dtype="<u4").tobytes())
            )
            patches.append((k + offset, bytes([128]) * amount))
        k += n + 1
        assert b[k - 1] == 0
    assert k == len(b)


def feed(s, rid, polys, bone, matname, changes, added):
    b = s["b"]
    v, uv, idx = geometry(s)
    q = np.asarray(polys)
    norm = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    tang = q[:, 1] - q[:, 0]
    assert np.all(np.linalg.norm(norm, axis=1) > 1.0e-10)
    nv = len(q) * 3
    nt = len(q)
    render = bytearray()
    for tri, n, t in zip(q, directions(norm), directions(tang)):
        for pt in tri:
            render.extend(
                pk(
                    "5f16B2f",
                    *pt,
                    0.32,
                    0.32,
                    *n,
                    255,
                    *t,
                    0,
                    255,
                    0,
                    0,
                    0,
                    bone,
                    0,
                    0,
                    0,
                    0.0,
                    1.0,
                )
            )
    count = s["base"] + 12 + struct.unpack_from("<I", b, s["base"] + 8)[0] + 64
    assert struct.unpack_from("<II", b, count) == (s["nv"], s["nt"])
    assert s["nv"] + nv < 65536 and s["stride"] == 44
    struct.pack_into("<II", b, count, s["nv"] + nv, s["nt"] + nt)
    mark = s["substart"]
    for r, mat, a, num, c, d in list(stream(s)):
        if r == rid:
            assert mat == matname
            palette = struct.unpack_from("<%dI" % s["nums"][r], b, mark + 20)
            assert s["refs"][palette[bone]] == (14 if not bone else 17)
            ins = c + d
            before = a + num
            assert idx[:before].max() < ins and (before == len(idx) or idx[before:].min() >= ins)
            idx[before:] += nv
            struct.pack_into("<4I", b, mark + 4, a, num + nt, c, d + nv)
            changes.extend(
                [
                    (s["k"] + 44 * ins, bytes(render)),
                    (
                        s["k"] + 44 * s["nv"] + 6 * before,
                        np.arange(ins, ins + nv, dtype="<u2").tobytes(),
                    ),
                ]
            )
            added[s["j"]] = (ins, nv)
        elif r > rid:
            struct.pack_into("<4I", b, mark + 4, a + nt, num, c + nv, d)
        mark += 20 + s["nums"][r] * 4
    bb = envelope(s)
    assert struct.unpack_from("<6I", b, bb + 24) == (1, 0, 0, s["nt"], 0, s["nv"])
    pts = np.vstack([q.reshape(-1, 3), v])
    struct.pack_into(
        "<6f6I", b, bb, *pts.min(0), *pts.max(0), 1, 0, 0, s["nt"] + nt, 0, s["nv"] + nv
    )


def patch(data, front_liners):
    frame = np.frombuffer(data, "<f4", count=16, offset=data.index(b"BoneSteering\0") + 13).reshape(
        4, 4
    )
    assert frame[3, 2] > 0
    ducts = []
    for c, d in [
        ((0.820, 1.161, 0), (0.012, 0.298, 1.350)),
        ((0.772, 1.263, 0.631), (0.010, 0.142, 0.199)),
        ((0.772, 1.263, -0.631), (0.010, 0.142, 0.199)),
        ((0.796, 1.064, 0.624), (0.010, 0.256, 0.205)),
        ((0.796, 1.064, -0.624), (0.010, 0.256, 0.205)),
        ((0.707, 1.176, -0.022), (0.010, 0.146, 0.390)),
        ((0.696, 1.168, 0.288), (0.026, 0.106, 0.210)),
        ((0.843, 1.104, 0.000), (0.012, 0.196, 1.453)),
        ((1.046, 0.939, 0.000), (0.014, 0.226, 1.228)),
    ]:
        ducts.extend(prism(c, d))
    spoke = []
    for sg in (-1, 1):
        for delta, dims in [
            ((0.002, 0.003, sg * 0.103), (0.059, 0.004, 0.058)),
            ((-0.031, 0.000, sg * 0.099), (0.015, 0.004, 0.048)),
        ]:
            spoke.extend(prism(np.array(delta) @ frame[:3, :3] + frame[3, :3], dims, frame[:3, :3]))
    added = {}
    ins = []
    registry = []

    def modify(s):
        j = s["j"]
        if s["bones"]:
            registry.append((j, s["nv"]))
        if j == 53:
            handles(s)
        if j == 36:
            feed(s, 0, ducts, 0, "Negro5", ins, added)
        if j == 52:
            assert s["node"] == "GuardafangoPlastico.001"
            feed(s, 0, front_liners, 0, "Negro7", ins, added)
        if j == 96:
            feed(s, 7, spoke, 1, "Negro7", ins, added)

    b = bytearray(process(data, modify))
    assert set(added) == {36, 52, 96}
    tail(b, registry, added, ins)
    for i, chunk in sorted(ins, reverse=True):
        b[i:i] = chunk
    rs = []

    def verify(s):
        if s["bones"]:
            rs.append((s["j"], s["nv"]))
        if s["j"] in added or s["j"] == 53:
            v, uv, idx = geometry(s)
            for _, _, a, num, c, d in stream(s):
                ix = idx[a : a + num]
                assert ix.min() >= c and ix.max() < c + d
            assert np.isfinite(v).all() and np.max(np.abs(v)) < 4

    assert process(b, verify) == b
    tail(b, rs, {}, [])
    return bytes(b)
