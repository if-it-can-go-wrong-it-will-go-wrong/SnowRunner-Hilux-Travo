"""Independent physical LHD conversion. Transforms rigid islands and preserves the handedness of every legend."""

import re
import struct
import xml.etree.ElementTree as ET

import cluster
import numpy as np
from components import geometry, process, split, stream

bodypath = "prebuild/meshes/trucks_trv_hilux"
truckpath = "classes/trucks/travo_copy.xml"
cabin_nodes = {
    2,
    7,
    21,
    22,
    23,
    35,
    36,
    58,
    59,
    60,
    62,
    63,
    64,
    67,
    68,
    69,
    71,
    74,
    77,
    80,
    81,
    90,
    96,
}
MIRROR = np.diag([1.0, 1.0, -1.0])


def fix_xml(buf):
    t = buf.decode("utf8")
    # The supplied rear head turn and yaw limits already match the LHD scout template.
    for old, new, count in [
        ("(0.119; 0.762; -0.3753)", "(0.119; 0.762; 0.3752)", 1),
        ("(0.491; 1.2683; -0.3753)", "(0.49098; 1.26827; 0.37515)", 1),
        ("(-0.06473; 1.48016; -0.37643)", "(-0.06473; 1.48016; 0.37643)", 2),
    ]:
        assert t.count(old) == count
        t = t.replace(old, new)
    t, c = re.subn(
        r"<Dashboard>.*?</Dashboard>", lambda _: cluster.gauges(None).decode("utf8"), t, flags=re.S
    )
    assert c == 1
    return t.encode("utf8")


def rotation(a, deg):
    t = np.deg2rad(deg)
    x, y, z = np.array(a) / np.linalg.norm(a)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def reorient(frame, s, stats):
    j = s["j"]
    r = s["refs"] if s["bones"] else []
    if 17 in r:
        # Each skinned node has its own inverse bind palette.
        struct.pack_into(
            "<16f", s["b"], s["matrixpos"] + 64 * r.index(17), *np.linalg.inv(frame).ravel()
        )
    if j not in cabin_nodes:
        return
    v, uv, idx = geometry(s)
    n = len(v)
    raw = v.copy().astype(float)
    x, y, z = raw.T
    assert s["stride"] == 44 and s["bones"]
    channel = np.ndarray((n, 8), "u1", buffer=s["b"], offset=s["k"] + 20, strides=(s["stride"], 1))
    old = channel.copy()
    norms = (old[:, :3].astype(float) - 128) / 127
    tangents = (old[:, 4:7].astype(float) - 128) / 127
    ids = np.arange(n)
    mirrored = np.ones(n, dtype=bool)
    glyphs = np.zeros(n, dtype=bool)
    mats = {m: (ids >= lo) & (ids < lo + nv) for _, m, _, __, lo, nv in stream(s)}
    groups = {}

    def tag(mask, desc):
        if not np.any(mask):
            return
        groups[desc] = groups.get(desc, 0) + int(np.sum(mask))

    def choose_components(test):
        for g in split(v, idx):
            a = np.min(raw[g], axis=0)
            b = np.max(raw[g], axis=0)
            mirrored[g] = test(g[0], (a + b) * 0.5, a, b)

    if j == 22:
        mirrored[y < 0.615] = False
    if j == 23:
        mirrored[x > 1.3] = False
    if j == 36:
        choose_components(lambda i, c, a, b: c[0] > 0.550 and c[1] > 0.880 and b[0] < 1.135)
    if j == 74:
        choose_components(lambda i, c, a, b: i in (7881, 36771))
    if j == 77:
        choose_components(lambda i, c, a, b: b[0] < 0.630 and c[1] > 1.24 and abs(c[2]) < 0.15)
    if j == 96:
        mirrored[:] = False
    # Leave roof-mounted buttons, USB ports for rear seats and mirror speakers in place.
    if j in (58, 69):
        choose_components(lambda i, c, a, b: c[1] < 1.540 or (j == 69 and abs(c[2]) > 0.125))
    if j in (60, 62):
        choose_components(lambda i, c, a, b: c[0] >= -0.10)
    if j in (59, 63):
        choose_components(lambda i, c, a, b: not (c[1] > 1.275 and abs(c[2]) > 0.663))
    # Apply the reflected transformation to geometry only. Restore labels by button below.
    v[mirrored, 2] *= -1
    norms[mirrored, 2] *= -1
    tangents[mirrored, 2] *= -1

    def rigid(mask, descr, shift=(0, 0, 0), A=None, center=None):
        if not mask.any():
            return
        if A is None:
            A = np.eye(3)
        if center is None:
            center = np.zeros(3)
        assert np.linalg.det(A) > 0.99
        v[mask] = (raw[mask] - center) @ A.T + center + shift
        norms[mask] = (old[mask, :3].astype(float) - 128) / 127 @ A.T
        tangents[mask] = (old[mask, 4:7].astype(float) - 128) / 127 @ A.T
        mirrored[mask] = False
        glyphs[mask] = True
        tag(mask, descr)

    def word(mask, desc, centerZ=None, plane=None, offset=(0, 0, 0)):
        # An extra reflection in the glyph's own transverse axis keeps lettering right reading,
        # even on inclined and curved faces. The composite matrix is a proper rotation.
        if not mask.any():
            return
        p = raw[mask]
        centre = (p.max(0) + p.min(0)) / 2
        if centerZ is not None:
            centre[2] = centerZ * 0.001
        axis = np.array([0.0, 0.0, 1.0])
        if plane is not None:
            a = np.array(plane, dtype=float)
            axis = a / np.linalg.norm(a)
        A = MIRROR @ (np.eye(3) - 2 * np.outer(axis, axis))
        rigid(mask, desc, MIRROR @ centre - centre + offset, A, centre)

    if j == 7:
        # The two original HILUX words face their own doors. Move them without reversing any letter.
        for sg in (-1, 1):
            mask = mats["Blanco"] & (z * sg > 0)
            rigid(mask, "HILUX floor mat", (-sg * 0.00833, 0.0006, -sg * 1.14445))
    if j == 77:
        rigid(mirrored.copy(), "volume rocker housings", (0, 0, -0.060))
    if j == 96:
        # Only the steering section of this node is bound to the steering bone.
        # The chassis shares the same mesh data stream. Preserve those vertices byte for byte.
        sel = y > 1.09
        assert sel.sum() == 16092 and np.all(sel[idx].sum(1) % 3 == 0)
        pivot = frame[3, :3].astype(float).copy()
        pivot[2] *= -1
        axis = frame[0, :3].astype(float)
        axis /= np.linalg.norm(axis)
        A = np.eye(3) + (0.18318 / 0.18834 - 1) * np.outer(axis, axis)
        v[sel] = (raw[sel] - pivot) @ A.T + frame[3, :3]
        norms[sel] = norms[sel] @ np.linalg.inv(A)
        tangents[sel] = tangents[sel] @ A
        # The factory mesh buries some cruise keys by up to 1.4 mm in the switch cover.
        front = -(frame[1, :3].astype(float))
        front /= np.linalg.norm(front)
        bank = sel & mats["Blanquito"] & (z < -0.448) & (y > 1.254) & (y < 1.292)
        v[bank] -= 0.00120 * front
        tag(sel, "LHD steering, TOYOTA and intact buttons")
        glyphs[sel] = True
    if j == 67:
        choose = (x > 0.90) & (y < 0.85) & (z < -0.35)
        rigid(choose, "pedal pads, throttle right", (0, 0, 0.810))
        rest = next(a for a in split(raw, idx) if 3123 in a)
        assert len(rest) == 299
        mask = np.zeros(n, bool)
        mask[rest] = True
        rigid(mask, "footrest on driver left", (-0.004, 0.003, 0.781))
    if j == 68:
        for a in split(raw, idx):
            c = (raw[a].min(0) + raw[a].max(0)) * 0.5
            if (c[0] > 0.906 and c[2] < -0.35 and c[1] < 1.009) or a[0] == 4573:
                mask = np.zeros(n, bool)
                mask[a] = True
                rigid(mask, "pedal arms", (0, 0, 0.810))
    if j == 58:
        m = mats["Blanquito"]
        rigid(m & (y > 1.245) & (y < 1.32), "VOL- power VOL+", (0, 0, -0.060))
        rigid(m & (y > 1.19) & (y < 1.23), "hazard triangle", (0, 0, -0.060))
        rigid(m & (y < 1.064) & (z > -0.043) & (z < 0.043), "MTS DRIVE MODE and MODE SELECT")
        word(m & (z > 0.075) & (y < 1.064), "traction and hill assist", 88.9)
        word(m & (z > 0.050) & (z < 0.075) & (y < 1.064), "stop start and rear lock", 61.9)
        word(m & (z < -0.08) & (z > -0.115), "2H 4H PUSH 4L", -93.1)
        word(m & (z < -0.60) & (z > -0.63), "DPF", -615)
        word(m & (z < -0.63) & (y < 1.06), "IDLE UP", -638.2)
        word(m & (z < -0.63) & (y >= 1.06), "automatic beam", -638.2)
        word(
            mats["AzulFuerte"] & (x > 0.50) & (x < 0.510) & (y > 0.973) & (y < 0.981),
            "P",
            19.1,
            offset=(0, 0.00371, 0),
        )
        word(mats["AzulFuerte"] & (y > 1.06) & (y < 1.1) & (z > 0), "USB charge")
        word(mats["AzulFuerte"] & (y > 1.06) & (y < 1.1) & (z < 0), "USB data")
        # Wireless charging warning sticker and pictograms are a single directional graphic.
        for a in split(raw, idx):
            c = (raw[a].min(0) + raw[a].max(0)) * 0.5
            if 0.56 < c[0] < 0.60 and 0.95 < c[1] < 0.957 and abs(c[2]) < 0.079:
                mask = np.zeros(n, bool)
                mask[a] = True
                rigid(mask, "charge tray warning")
    if j == 60:
        # Toyota Europe has OFF FRONT REAR on the driver's left, and SYNC/recycle/A/C on the right.
        # The RHD labels on the two demisters were in the reverse order for that cluster.
        m = mats["Blanquito"] & (y > 1.15)
        word(m & (z < -0.065), "AUTO and fan OFF", -77.50)
        word(m & (z > -0.065) & (z < -0.05), "REAR moves to 3rd position", -46.85)
        word(m & (z > -0.05) & (z < -0.025), "FRONT moves to 2nd position", -46.85)
        word(m & (z > 0.126), "A/C and heated wheel", 137.70)
        word(m & (z > 0.107) & (z < 0.126), "recirculation", 117.0)
        word(m & (z > 0.085) & (z < 0.107), "SYNC", 96.6)
        rigid(
            m & (x > 0.579) & (abs(z - 0.03) < 0.058),
            "dual temperatures and ventilation",
            (-0.00462, 0.0043, -0.060),
        )
        word(mats["Blanquito"] & (y < 1.10) & (y > 1.035), "collision OFF", -615)
        word(mats["Blanquito5"] & (y < 1.1) & (y > 1.03), "brake control", -592)
        m = mats["Blanquito5"]
        # Text follows the curvature of the rotary light switch.
        word(
            m & (ids >= 3728) & (ids < 3775) | (m & (ids >= 4334) & (ids < 4378)),
            "AUTO stalk",
            -534.4,
            (0.415, -0.269, 1.0),
        )
    if j == 63:
        rigid(ids < 4, "navigation and radio", (0, 0, -0.060))
        glass = next(a for a in split(raw, idx) if 527 in a)
        assert len(glass) == 1534
        # The two original opaque lenses hid the panel. Keep their rolled edges as a sunshade.
        v[glass, 0] = np.maximum(
            v[glass, 0], cluster.cx + 0.003 + (v[glass, 1] - cluster.cy) * 0.14
        )
        a = np.arange(1694, 1698)
        mirrored[a] = False
        glyphs[a] = True
        for i, sx, sy in [(0, 1, -1), (1, -1, -1), (2, -1, 1), (3, 1, 1)]:
            v[a[i]] = cluster.point(sx * cluster.width * 0.5, sy * cluster.height * 0.5)
        uv[a] = cluster.uv
        norms[a] = cluster.normal
        tangents[a] = [0, 0, -1]
        tag(ids >= n - 4, "12.3 cluster")
    if j == 64:
        m = mats["Blanquito"]
        word(m & (x < 0.420), "seat heat L and R", -52.1)
        word(m & (x > 0.420) & (z < -0.05), "HOLD", -63.7)
        word(m & (x > 0.420) & (z < 0.0) & (z > -0.05), "park brake", -41.8)
        word(m & (x > 0.420) & (z > 0.015), "R N D", 19.1, offset=(0, 0.00371, 0))
        word(m & (x > 0.420) & (z > 0) & (z < 0.012), "+ S -", 7.4, offset=(0, 0.00371, 0))
    if j == 69:
        m = mats["Blanquito"]
        word(m & (z < -0.20) & (z > -0.25), "ENGINE START STOP", -216.2)
        word(m & (z < -0.55) & (z > -0.65), "AC 220V", -592.25)
        word(m & (z < -0.65), "VIEW", -664.7)
    if j == 90:
        m = mats["Blanquito"] & (z < 0)
        word(m & (x > 0.596), "door mirror AUTO", -685.1, (0.056, -0.174, 1))
        word(m & (x > 0.56) & (x < 0.574), "door L R", -686.9, (-0.072, -0.158, 1))
        word(m & (x > 0.54) & (x < 0.560), "door locks", -686.9, (-0.072, -0.158, 1))
    # A straddling face would cause a stretched spike or backface.
    assert (mirrored[idx].sum(1) % 3 == 0).all(), (j, idx[mirrored[idx].sum(1) % 3 != 0][:9])
    dots = raw[idx[:, 0]] - raw[idx[:, 1]]
    np.linalg.norm(dots, axis=1)
    for direction in (1, 2):
        dist = np.linalg.norm(raw[idx[:, 0]] - raw[idx[:, direction]], axis=1)
        newdist = np.linalg.norm(v[idx[:, 0]] - v[idx[:, direction]], axis=1)
        fail = (np.abs(newdist - dist) > 0.00003) & (np.maximum(dist, newdist) > 0.00001)
        if j not in (96, 63):
            assert not fail.any(), (j, idx[fail][:3], dist[fail][:3], newdist[fail][:3])
        else:
            assert np.max(np.abs(newdist - dist)) < 0.055
    flip = mirrored[idx[:, 0]]
    idx[flip] = idx[flip][:, [0, 2, 1]]
    modified = mirrored | glyphs
    for start, nc in ((0, norms), (4, tangents)):
        q = nc[modified]
        channel[modified, start : start + 3] = np.clip(
            np.rint(q * 127 / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 0.0001) + 128),
            0,
            255,
        )
    channel[mirrored, 7] = 255 - old[mirrored, 7]
    assert np.isfinite(v).all() and np.abs(v).max() < 4
    bbox = s["substart"] + s["ns"] * 20 + sum(s["nums"]) * 4 + 2 * s["bones"]
    struct.pack_into("<6f", s["b"], bbox, *v.min(0), *v.max(0))
    stats[j] = dict(
        groups=groups,
        name=s["node"],
        vertices=n,
        mirrored=int(mirrored.sum()),
        rotated=int(glyphs.sum()),
    )


def lhd(data):
    stats = {}
    b = bytearray(data)
    at = b.index(b"BoneSteering\0") + 13
    frame = np.frombuffer(b, dtype="<f4", count=16, offset=at).reshape(4, 4).copy()
    assert np.allclose(frame[3, :3], [0.49098, 1.26827, -0.37515], atol=1.0e-5)
    frame[3, 2] *= -1
    b[at : at + 64] = frame.tobytes()
    geom = process(b, lambda s: reorient(frame, s, stats))
    assert len(geom) == len(data)
    # Resolve a case-sensitive material typo and match the dark Invincible cabin.
    size = int.from_bytes(geom[:4], "little")
    head = ET.fromstring(geom[4 : 3 + size])
    materials = {m.get("Name"): m for m in head.findall("Material")}
    materials["Rojollumina"].set("Name", "RojoIlumina")
    materials["Negro9"].set("AlbedoMap", materials["Negro8"].get("AlbedoMap"))
    for name, shade in [
        ("NegritoClaroPiso", "Negro8"),
        ("Alcantara", "Negro7"),
        ("MetalGris", "GrisOscuroNegro"),
    ]:
        materials[name].set("AlbedoMap", materials[shade].get("AlbedoMap"))
    for name in ("Blanquito", "Blanquito5"):
        materials[name].set("EmissiveMap", materials["GrisOscuroNegro"].get("AlbedoMap"))
    h = ET.tostring(head, encoding="utf-8", xml_declaration=False) + b"\n\0"
    cabin = struct.pack("<I", len(h)) + h + geom[4 + size :]
    return cabin


def create(z):
    return {
        bodypath: lhd(z.read(bodypath)),
        truckpath: fix_xml(z.read(truckpath)),
        cluster.needlepath: cluster.pointer(z.read(cluster.needlepath)),
    }
