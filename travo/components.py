"""Read the vertex streams of the installed vehicle in memory."""

import struct

import numpy as np
import rig


def process(data, fn):
    return bytes(rig.geom(data, visit=fn))


def stream(s):
    ns = s["ns"]
    b = s["b"]
    off = s["substart"]
    for r in range(ns):
        mi, start, nt, lo, n = struct.unpack_from("<5I", b, off)
        yield r, s["mats"][mi], start, nt, lo, n
        off += 20 + (4 * s["nums"][r] if s["bones"] else 0)


from collections import defaultdict


def geometry(s):
    v = s["verts"]
    nv = s["nv"]
    b = s["b"]
    stride = s["stride"]
    offset = s["k"]
    s["node"]
    uv = np.ndarray((nv, 2), "<f4", buffer=b, offset=offset + 12, strides=(stride, 4))
    idx = np.ndarray((s["nt"], 3), "<u2", buffer=b, offset=offset + nv * stride)
    return v, uv, idx


def split(v, idx):
    # Weld duplicate render vertices, accounting for UV seams and flat-shaded edges.
    mapping = {}
    weld = [
        mapping.setdefault(tuple(pt), j)
        for j, pt in enumerate(np.rint(v * 100000).astype("int32").tolist())
    ]

    def find(i):
        while weld[i] != i:
            weld[i] = weld[weld[i]]
            i = weld[i]
        return i

    for i, j, k in idx.tolist():
        r = find(i)
        weld[find(j)] = r
        weld[find(k)] = r
    group = defaultdict(list)
    for i in range(len(v)):
        group[find(i)].append(i)
    return [np.asarray(c, dtype="i") for c in group.values()]
