import struct

import numpy as np


def geom(data, scale=1, verbose=False, rig=False, visit=None):
    edits = []
    bind = {}
    anchor = {}

    def frame(x, y, z):
        a = np.eye(4, dtype="<f4")
        a[3, :3] = [x, y, z]
        return a

    def patch(at, n, value):
        edits.append((at, n, value))

    def word(i):
        return struct.pack("<i", i)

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
    if rig:
        assert count == 108
        fx = 1.755 * 3.085 / 3.755
        fy = 0.45 * S[1]
        hz = 0.765 - 0.092
        pivot = np.array([0.60843, 1.61567, -0.43864]) * S + [0, 0.018, 0]
        st = frame(*(pivot + np.array([-0.00135, -0.0031, 0.00012])))
        st[:2, :2] = [[0.394718, 0.918802], [-0.918802, 0.394718]]
        anchor = {
            16: frame(fx - 3.085, fy, 0),
            17: st,
            19: frame(fx, fy, 0),
            108: frame(fx, fy, hz),
            109: frame(fx, fy, -hz),
            110: frame(fx, fy, 0),
        }
        bind = {i: np.linalg.inv(v).astype("<f4").tobytes() for i, v in anchor.items()}
        patch(size + 8, 4, word(111))
    for j in range(count):
        scale = S
        base = k
        parent, id, links, _ = take("4h")
        node = name()
        pos = mat()
        # A quantized collision tree has one common units-to-grid factor.
        if node.lower().startswith("cdt_"):
            scale = float(S[0])
        if rig and j in (11, 12, 14):
            assert links == 96
            patch(base + 4, 2, struct.pack("<h", 95))
        if rig and j in anchor:
            patch(k - 64, 64, anchor[j].tobytes())
        nv = take()
        if verbose and (j < 18 or "cdt" in node.lower()):
            print(j, node, parent, pos.round(3), nv)
        if not nv:
            continue
        nt = take()
        label = name()
        _, nm, _ = take("3i")
        mats = [name() for i in range(nm)]
        bones = take()
        matrixpos = k
        for i in range(bones):
            mat()
        k += 2
        if not bones:
            box()
            ns = take()
            substart = k
            k += 20 * ns
        else:
            k += 2
            ns = take()
            nums = [take() for _ in range(ns)]
            substart = k
            k += 20 * ns + sum(nums) * 4
            refs = list(struct.unpack_from("<" + "H" * bones, b, k))
            if rig:
                if node == "SSVJ":
                    assert refs == [11, 12, 14, 15, 16, 17, 18, 19] and nums == [1] * 5
                    refs[:3] = [108, 109, 110]
                    patch(k, 6, struct.pack("<3H", *refs[:3]))
                    for r in range(ns):
                        values = [0, 1, 2] if r == 0 else [0, 1]
                        patch(substart - 4 * ns + 4 * r, 4, word(len(values)))
                        patch(substart + 24 * r + 20, 4, b"".join(map(word, values)))
                if node == "Pantallas y Piezas Interior3":
                    assert mats[2] == "Aluminio2" and nums == [1] * 7
                    patch(substart + 48, 4, word(0))
                for ix, r in enumerate(refs):
                    if r in bind:
                        patch(matrixpos + 64 * ix, 64, bind[r])
            k += bones * 2
            box()
            k += 24
        fields = [take("4H") for _ in range(take())]
        k += 8
        stride = sum({0: 12, 5: 8, 0x605: 8}.get(r[3], 4) for r in fields)
        assert fields[0][3] == 0
        verts = arr(nv, stride)
        assert np.max(abs(verts)) < 100
        if visit is not None:
            visit(locals())
        original = verts.copy()
        if any(m.startswith("Carroceria") for m in mats) and stride >= 28:
            uv = np.ndarray((nv, 2), "<f4", buffer=b, offset=k + 12, strides=(stride, 4))
            off = substart
            for q in range(ns):
                mi, _, _, lo, npts = struct.unpack_from("<5I", b, off)
                off += 20 + (4 * nums[q] if bones else 0)
                if mats[mi].startswith("Carroceria"):
                    assert lo + npts <= nv
        verts *= scale
        if rig and node.startswith("SSVJ"):
            front = node == "SSVJ"
            for side in (-1, 1):
                sel = original[:, 2] * side > 0
                rotor = original[:4930][sel[:4930]]
                center = (rotor.min(0) + rotor.max(0)) / 2
                new = [
                    fx if front else fx - 3.085,
                    fy,
                    side * ((0.765 if front else 0.7775) - 0.048),
                ]
                verts[sel] = (original[sel] - center) * [0.804, 0.804, 0.63] + new
            if front:
                assert fields[5][1] == 32
                idx = np.ndarray((nv, 4), "u1", buffer=b, offset=k + 32, strides=(stride, 1))
                idx[:, 0] = (original[:, 2] < 0).astype("u1")
                idx[np.argmin(abs(original[:4930, 2])), 0] = 2
        if rig and node == "Volante":
            sel = (original[:, 0] > 0.25) & (original[:, 1] > 1.35) & (original[:, 2] < -0.17)
            verts[sel] = (original[sel] - [0.60843, 1.61567, -0.43864]) * 0.823 + pivot
        if rig and node == "Pantallas y Piezas Interior3":
            uv = np.ndarray((nv, 2), "<f4", buffer=b, offset=k + 12, strides=(stride, 4))
            uv[:4] = [[0.998, 0.514], [0.998, 0.994], [0.002, 0.514], [0.002, 0.994]]
            verts[:4, 0] -= 0.004
            uv[1676:1752] = [0.001, 0.001]
            uv[1694:1698] = [[0.998, 0.49], [0.002, 0.49], [0.002, 0.006], [0.998, 0.006]]
            verts[1694:1698, 0] -= 0.011
        if stride >= 28 and not np.all(S == 1):
            for ix in [20, 24]:
                packed = np.ndarray((nv, 3), "u1", buffer=b, offset=k + ix, strides=(stride, 1))
                normal = (packed.astype(float) - 128) * (1 / S if ix == 20 else S)
                packed[:] = np.clip(
                    np.rint(
                        normal
                        * (127 / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1))
                        + 128
                    ),
                    0,
                    255,
                )

        if node in ("Caucho1", "Rin1") and S[0] != 1:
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
    if rig:
        extra = b""
        for i, nm in enumerate(["BoneRackLeft", "BoneRackRight", "BoneRack"]):
            namebytes = nm.encode() + b"\0"
            extra += (
                struct.pack("<hhhhI", 19, 108 + i, 1, 0, len(namebytes))
                + namebytes
                + frame(0, 0, [hz, -hz, 0][i]).tobytes()
                + word(0)
            )
        patch(k, 0, extra)
        k += 4
        assert take() == 4
        for _ in range(4):
            name()
            scale = S
            mat()
            k += 16
        b = bytearray(b)
        for at, n, val in sorted(edits, reverse=True):
            b[at : at + n] = val
    assert k <= len(b)
    if verbose:
        print("remaining", len(b) - k, b[k : k + 45])
    return b
