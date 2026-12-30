import struct

import numpy as np


def geom(data, scale=1, verbose=False):
    b = bytearray(data)
    k = 0

    def take(fmt="i"):
        nonlocal k
        v = struct.unpack_from("<" + fmt, b, k)
        k += struct.calcsize("<" + fmt)
        return v[0] if len(v) == 1 else v

    def name():
        nonlocal k
        n = take()
        assert 0 < n < 4097, (k, n, b[k - 16 : k + 32])
        k += n
        return b[k - n : k - 1].decode("cp1251", "replace")

    def arr(count, step=12, off=0):
        return np.ndarray((count, 3), "<f4", buffer=b, offset=k + off, strides=(step, 4))

    def box():
        nonlocal k
        a = arr(2)
        a *= scale
        k += 24
        return a

    def mat():
        nonlocal k
        a = arr(1, 12, 48)
        a *= scale
        k += 64
        return a[0]

    S = np.broadcast_to(scale, 3).astype(float)
    scale = S
    size = take()
    k = size + 8
    count = take()
    bounds = box()
    k += 4
    if verbose:
        print("nodes", count, bounds)
    for j in range(count):
        scale = S
        parent, id, links, _ = take("4h")
        node = name()
        pos = mat()
        # A quantized collision tree has one common units-to-grid factor.
        if node.lower().startswith("cdt_"):
            scale = float(S[0])
        nv = take()
        if verbose and (j < 18 or "cdt" in node.lower()):
            print(j, node, parent, pos.round(3), nv)
        if not nv:
            continue
        nt = take()
        name()
        _, nm, _ = take("3i")
        [name() for i in range(nm)]
        bones = take()
        for i in range(bones):
            mat()
        k += 2
        if not bones:
            box()
            ns = take()
            k += 20 * ns
        else:
            k += 2
            ns = take()
            nums = [take() for _ in range(ns)]
            k += 20 * ns + sum(nums) * 4 + bones * 2
            box()
            k += 24
        fields = [take("4H") for _ in range(take())]
        k += 8
        stride = sum({0: 12, 5: 8, 0x605: 8}.get(r[3], 4) for r in fields)
        assert fields[0][3] == 0
        verts = arr(nv, stride)
        assert np.max(abs(verts)) < 100
        verts *= scale
        if node == "Caucho1" and S[0] != 1:
            # Preserve the bead and give the 18in rim a continuous seat.
            rad = np.linalg.norm(verts[:, :2], axis=1)
            verts[:, :2] *= np.interp(rad, [0, 0.51, 1.0], [1.19, 1.19, 1.0])[:, None]
        if verbose and nv > 10000 and j < 10:
            print("v", verts.min(0), verts.max(0))
        k += nv * stride + nt * 6
        flag = take("H")
        if not node.lower().startswith("cdt_"):
            k += 2
        elif flag in (4, 5):
            k += 1
            n = take()
            k += n
            offset = arr(1)
            offset *= scale
            k += 12
            inv = np.frombuffer(b, dtype="<f4", count=1, offset=k)
            inv /= scale
            k += 4
            if take("B"):
                mat()
        elif flag == 1028:
            mat()
        elif flag in (0, 1):
            if take("H"):
                mat()
        else:
            print("flag", node, flag, k, b[k : k + 15])
            raise ValueError()
    assert k <= len(b)
    if verbose:
        print("remaining", len(b) - k, b[k : k + 45])
    return b
