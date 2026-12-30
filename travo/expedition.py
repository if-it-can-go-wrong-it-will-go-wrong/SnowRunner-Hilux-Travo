"""Original AT40-style wheel. Millimetres in the model, negative Z outboard.

The Icelandic Hilux uses 40-inch tyres and 17x12 wheels. The silver eight-spoke
design and -70 offset are an approximation based on the AT wheel catalogue.
Keep the internal AT39 part names so existing trucks retain their parts.
"""

import math
import struct
import xml.etree.ElementTree as ET

import numpy as np

from components import process
from fitment import envelope
from glazing import texture

RADIUS = 508
WIDTH = 345.44  # nominal 40x13.50R17, modelled 13.6" section
PITCHES = 36
TRACK = {35: (1650, 1660), 37: (1650, 1660), 40: (1740, 1750)}
PART = "trv_at39"

# Albedo, then metal / roughness / occlusion. Do not reuse the embossed
# normal map from the stock tread or the centre cap of a different wheel.
FINISH = {
    "mt40": ((44, 46, 48, 254), (0, 206, 192, 254)),
    "alloy40": ((172, 178, 184, 254), (188, 108, 222, 254)),
    "dish40": ((106, 112, 120, 254), (164, 120, 174, 254)),
}


def textures(donor):
    base = "prebuild/textures/pct/trucks_"
    for kind, maps in FINISH.items():
        for suffix, color in zip(("__d_a.pct", "__sh_d.pct"), maps):
            yield base + "trv_" + kind + suffix, texture(donor.read(base + "Glasss" + suffix), color)


def fit(td):
    # Offsets are measured from the existing wheel positions, on each side.
    # Arctic Trucks UK drawings give both 35 and 37 the same track. Move each
    # 40 out by another 45 mm from ET -25. Keep the steering rack and hubs.
    wheels = td.findall("Wheels/Wheel")
    base = [float(w.get("Pos")[:-1].split(";")[-1]) for w in wheels[::2]]
    assert base == [0.765, 0.7775]
    for size, track in TRACK.items():
        key = PART if size == 40 else f"trv_at{size}"
        item = td.find(f'CompatibleWheels[@Type="{key}"]')
        f, r = [f"{mm / 2000 - ref:.4f}" for mm, ref in zip(track, base)]
        item.attrib.update(OffsetZ=f, RearOffsetZ=r)
        if size == 40:
            item.set("Scale", str(RADIUS / 1000))


def wheel_class():
    # The M/T uses the three ScoutMudtires coefficients and off-road tracks.
    # Keep deformation between ScoutDefault and ScoutSoft for the heavy camper.
    section = f"{WIDTH / RADIUS:.8f}"
    return f"""<TruckWheels DamageCapacity="80" Radius="1" Width="{section}" WidthRear="{section}">
  <TruckTires>
    <TruckTire Mesh="wheels/{PART}_tire" Name="{PART}_tire" RearMassScale="1" Mass="64">
      <GameData Price="2200" UnlockByExploration="false" UnlockByRank="1">
        <UiDesc UiDesc="UI_TRVC_AT40_DESC" UiName="UI_TRVC_AT40" />
      </GameData>
      <WheelTracks TextureAlpha="tracks/offroad_alpha__s_d.tga" TextureHeight="tracks/offroad_height__s_d.tga" />
      <WheelSoftness RadiusOffset="0.045" SoftForceScale="0.23" />
      <WheelFriction BodyFriction="3.0" BodyFrictionAsphalt="0.5" SubstanceFriction="1.6" UiName="UI_TIRE_TYPE_MUDTIRES_NAME" />
    </TruckTire>
  </TruckTires>
  <TruckRims>
    <TruckRim Mesh="wheels/{PART}_rim" Name="{PART}_rim">
      <GameData><UiDesc UiName="UI_TRVC_AT40_RIM" UiDesc="UI_TRVC_AT40_RIM_DESC" /></GameData>
    </TruckRim>
  </TruckRims>
</TruckWheels>""".encode()


def polar(radius, angle, z):
    return (radius * math.cos(angle), radius * math.sin(angle), z)


def quad(faces, a, b, c, d):
    faces.extend(((a, b, c), (a, c, d)))


def turn(groups, profile, segments=96, centre=(0, 0), phase=0):
    """Turn a radial cross-section from its inner face towards the observer."""
    for i in range(segments):
        x, y = centre
        a = phase + math.tau * i / segments
        b = phase + math.tau * (i + 1) / segments
        def p(r, t, z):
            return (x + r * math.cos(t), y + r * math.sin(t), z)
        for (r, z, m), (s, h, _) in zip(profile, profile[1:]):
            quad(groups[m], p(r, a, z), p(s, a, h), p(s, b, h), p(r, b, z))


def rim():
    # Five material slots match the rim resource. The closed cap hides the
    # six vehicle fasteners. The two face screws retain the cap.
    g = [[] for _ in range(5)]
    turn(g, [
        (215.9, -152.4, 1), (225, -155, 1), (228, -159, 1), (227, -163, 1),
        (222, -165, 1), (214, -164, 1), (210, -160, 1), (207, -149, 3),
        (200, -54, 3), (199, -33, 2), (193, -29, 1), (187, -28, 3),
        (185, -25, 3), (185, -9, 3), (198, -5, 0), (200, 125, 3),
        (204, 148, 3), (213, 159, 3), (224, 159, 3), (225, 155, 3),
        (215.9, 152.4, 3), (215.9, -152.4, 0),
    ])
    turn(g, [
        (0.1, 163, 0), (48, 163, 0), (54, 156, 0), (54, 70, 3),
        (80, 70, 3), (89, 55, 3), (94, 24, 2), (94, 16, 2),
        (92, 14, 1), (47, 10, 0), (45, 10, 0), (44, 5, 2), (42, 3, 1),
        (37, 1, 1), (0.1, -2, 1),
    ])
    for i in range(8):
        a = (i + 0.5) * math.pi / 4
        # Two raised lands on each spoke with a recessed central channel.
        rows = []
        for radius, half_angle, z in [
            (46, 21.9, 9.3), (92, 21.9, 13.3), (95, 21.8, 14.0),
            (98, 16.7, 13.2), (102, 13.1, 12.2), (110, 10, 10),
            (122, 7.5, 5), (140, 6.1, -3), (167, 5.8, -16),
            (184, 6.3, -26), (195, 7.2, -30),
        ]:
            h = math.radians(half_angle)
            c = 1.4 / radius
            bevel = 2.2 / radius
            rows.append([polar(radius, a + u, z + d) for u, d in (
                (-h, 22), (-h, 3), (-h + bevel, 0), (-c * 1.9, 0),
                (-c, 2.4), (c, 2.4), (c * 1.9, 0), (h - bevel, 0),
                (h, 3), (h, 22),
            )])
        for inner, outer in zip(rows, rows[1:]):
            for j, mat in enumerate((3, 2, 1, 2, 0, 2, 1, 2, 3, 3)):
                k = (j + 1) % len(inner)
                quad(g[mat], inner[j], inner[k], outer[k], outer[j])
        for sign in (-1, 1):
            pos = polar(181, a + sign * .055, 0)[:2]
            turn(g, [(4, -21, 0), (4.1, -27, 2), (3, -28, 3), (0.1, -28, 3)], 8, pos)
    for a in (math.pi / 2, -math.pi / 2):
        turn(g, [(6, 14, 0), (6.2, 10, 2), (4, 8, 3), (3, 8, 4), (.1, 8, 4)],
             12, polar(80, a, 0)[:2])
        turn(g, [(6, -18, 0), (6, -32, 2), (4, -34, 0), (4, -49, 4), (.1, -50, 0)],
             12, polar(191, a, 0)[:2])
    return g


def half_profile():
    return [
        (215.6, 152.4), (224, 154), (234, 155), (241, 158), (246, 158),
        (247, 156), (259, 155), (270, 156), (273, 158), (276, 156.5),
        (293, 159), (316, 162), (345, 166), (373, 169), (395, 169.5),
        (398, 171), (402, 171), (405, 169), (432, 166), (452, 162),
        (469, 155), (479, 144), (484, 126), (488, 95), (490, 47),
    ]


def tread():
    """A continuous carcass, staggered shoulder scoops and raised sidewall lugs."""
    faces = []
    half = half_profile()
    turn([faces], [(r, z, 0) for r, z in half + [(490.5, 0)] +
                   [(r, -z) for r, z in reversed(half)]], PITCHES * 3)

    def lug(outline, project, flip):
        # Footprint, draft, then the small edge chamfer. The buried footprint
        # follows the carcass without introducing coincident tread faces.
        u0, v0 = (sum(x) / len(outline) for x in zip(*outline))
        prev = None
        for scale, level in [(1.02, 0), (.95, .85), (.87, 1)]:
            ring = [project(u0 + (u - u0) * scale, v0 + (v - v0) * scale, level)
                    for u, v in outline]
            if flip:
                ring.reverse()
            if prev:
                for j in range(len(ring)):
                    quad(faces, prev[j - 1], prev[j], ring[j], ring[j - 1])
            prev = ring
        centre = project(u0, v0, 1)
        for j in range(len(ring)):
            faces.append((ring[j - 1], ring[j], centre))

    for i in range(PITCHES):
        a = math.tau * i / PITCHES
        for side in (-1, 1):
            shift = 0 if side == 1 else .5
            t = a + shift * math.tau / PITCHES
            long = (i + (side == 1)) % 2

            def block(u, v, h):
                r = 508 - .00062 * v * v - .11 * max(v - 118, 0)
                return polar(r - (1 - h) * 28, t + u / 500, v * side)

            # Interleaved Z-shaped centre bars, asymmetric voids, notches on
            # alternate shoulders and a second stagger on the sidewall.
            lug([(-34, 12), (-6, 4), (14, 10), (18, 28), (32, 37),
                 (31, 65), (8, 71), (-13, 61), (-15, 42), (-31, 35)], block, side < 0)
            end = 78 if long else 88
            lug([(-52, end + 6), (-22, end), (1, end + 9), (3, 111),
                 (15, 121), (10, 149), (-15, 150), (-26, 142),
                 (-47, 148), (-55, 127)], block, side < 0)

            def guard(u, v, h):
                r = -v
                z = WIDTH / 2 - .00096 * (r - 412) ** 2 - .26 * max(0, r - 460)
                return polar(r, t + u / 475, (z - (1 - h) * 11) * side)

            bottom = -405 if long else -427
            lug([(-48, -479), (-8, -481), (3, -459), (-10, bottom - 6),
                 (-29, bottom), (-32, -444), (-49, -453)], guard, side < 0)
    return [faces]


def unit(v):
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    if length.min() < 1e-8:
        raise ValueError("Degenerate wheel geometry")
    return v / length


def serialise(template, tyre):
    """Write a new wheel stream using the installed mod's material slots."""
    groups = tread() if tyre else rim()
    start, group, counts, stride = (751, 679, 597, 32) if tyre else (2830, 2686, 2509, 28)
    size = int.from_bytes(template[:4], "little")
    assert size == (473 if tyre else 2388)
    head = bytearray(template[:start])
    total = 0
    for i, g in enumerate(groups):
        assert g
        struct.pack_into("<5I", head, group + 20 * i, i, total, len(g), total * 3, len(g) * 3)
        total += len(g)
    nv = total * 3
    assert nv < 65536
    struct.pack_into("<II", head, counts, nv, total)
    tri = np.round(np.concatenate(groups), 5)
    v = tri.reshape(-1, 3)
    xyz = v / RADIUS
    for bbox in (size + 12, group - 28):
        struct.pack_into("<6f", head, bbox, *xyz.min(0), *xyz.max(0))
    mats = {"Caucho": "mt40"} if tyre else {"Aluminio2": "alloy40", "M_RIMS_Grey_01_MatteSG": "dish40"}
    root = ET.fromstring(head[4 : size + 3])
    for m in root.findall("Material"):
        kind = mats.get(m.get("Name"))
        if kind:
            path = "trucks/trv_" + kind
            m.attrib.update(AlbedoMap=path + "__d_a.tga", ShadingMap=path + "__sh_d.tga")
            m.attrib.pop("NormalMap", None)
    header = ET.tostring(root, encoding="utf-8") + b"\0"
    head = struct.pack("<I", len(header)) + header + head[size + 4:]
    head = head.replace(b"Caucho1\0", b"Tyre40x\0").replace(b"Rin1\0", b"R40x\0")

    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    normals = np.repeat(unit(np.cross(e1, e2)), 3, axis=0)
    tangents = np.repeat(unit(e1), 3, axis=0)
    stream = np.zeros((nv, stride), dtype="u1")
    data = stream[:, :20].view("<f4")
    data[:, :3] = xyz
    data[:, 3:5] = .5 + xyz[:, :2] * (.46 if tyre else .98)
    zone = np.zeros(nv, dtype=int)
    ambient = np.full(nv, 128, dtype="u1")
    extent = (1., 1.)
    if tyre:
        r = np.linalg.norm(xyz[:, :2], axis=1)
        radial = xyz[:, :2] / r[:, None]
        t = np.arctan2(v[:, 1], v[:, 0]) / math.tau + .5
        # Additional wheel channel: radial direction, side flex, angle.
        flex = np.sign(v[:, 2]) * np.sqrt(np.clip(1 - r * r, 0, 1))
        flex *= np.minimum(1, np.abs(v[:, 2]) / 8.)
        stream[:, 28:] = np.rint(127.5 * (1 + np.column_stack((radial, flex, 2 * t - 1))))
        # Partition deformation data spatially. All coincident vertices
        # (including the smooth and hard sides of a lug) share the same cell.
        zone = (np.floor((t * PITCHES + .5) % PITCHES).astype(int) * 5 +
                np.digitize(v[:, 2], [-125, -48, 48, 125]))
        ambient = np.rint(127.5 * (1 + np.clip(v[:, 2] / (WIDTH * .5), -1, 1))).astype("u1")
        extent = (.225, .329)
        # Average only the casing. Keep individual tread faces and their
        # chamfers hard so shadows survive at normal gameplay distances.
        count = (len(half_profile()) * 2) * PITCHES * 3 * 6
        _, inv = np.unique(v[:count], axis=0, return_inverse=True)
        inv = inv.ravel()
        smooth = np.zeros((int(inv.max()) + 1, 3))
        np.add.at(smooth, inv, normals[:count])
        normals[:count] = unit(smooth)[inv]
        xy = radial[:count]
        tangents[:count] = np.column_stack((-xy[:, 1], xy[:, 0], np.zeros(count)))

    for k, vec in [(20, normals), (24, tangents)]:
        stream[:, k:k + 3] = np.clip(np.rint(vec * 127 + 128), 1, 255)
        stream[:, k + 3] = 0 if tyre and k == 24 else 255
    cells = [np.flatnonzero(zone == n).astype("<u4") for n in np.unique(zone)]
    tail = struct.pack("<IIIffI", 0, 0, 1, *extent, len(cells))
    tail += b"".join(struct.pack("<I", len(c)) + c.tobytes() for c in cells)
    raw = head + stream.tobytes() + np.arange(nv, dtype="<u2").tobytes() + bytes(4)
    raw += tail + ambient.tobytes() + b"\0"
    assert process(raw, lambda s: None) == raw
    return raw


def write(dst, mesh):
    for kind, source in [("tire", "wheels_Caucho1"), ("rim", "wheels_Rin1")]:
        data = serialise(mesh(source), kind == "tire")
        for prefix in ("wheel_", "wheels_"):
            dst.writestr("prebuild/meshes/" + prefix + PART + "_" + kind, data)
    dst.writestr("classes/wheels/" + PART + ".xml", wheel_class())


def clearance(data, body=False):
    """Relieve the low bumper corners, splash guards and front step returns.

    Apply one continuous mapping across seams. Keep the steering assembly,
    brake parts, collision hulls, liner inserts and all sockets untouched.
    """
    def offset(x, y, z):
        def fade(q, a, b):
            u = np.clip((q-a)/(b-a), 0., 1.)
            return u*u*(3 - 2*u)
        d = x - 1.4418575
        front = d > 0
        a = np.where(front, .39, .475)
        b = np.where(front, .825, .69)
        # Swept shoulder at the original 673 mm steering pivot.
        axis_y = np.where(front, .273 + .032 * fade(y, .54, .66), .273)
        radius2 = .523**2 + .347**2 - (y-axis_y)**2 - (np.abs(z)-.673)**2
        goal = np.sqrt(np.maximum(radius2, .01))
        delta = np.maximum(0., goal-a) * fade(np.abs(z), .386, .53)
        delta *= fade(y, np.where(front, .785, .625), np.where(front, .608, .515))
        # A monotone, piecewise linear longitudinal falloff preserves thin
        # panels. Avoid applying any of the displacement to the axle itself.
        weight = np.minimum(fade(abs(d), .24, a), np.clip((b-abs(d))/(b-a),0,1))
        return np.sign(d)*delta*weight

    def edit(s):
        if s["node"].lower().startswith("cdt_") or s["stride"] < 28:
            return
        if body and s["j"] not in (26,31,32,34,36,42,50,51,52,65,73,87,88):
            return
        v = s["verts"]
        xyz = v.astype(float)
        x,y,z = xyz.T
        d = offset(x,y,z)
        sel = abs(d) > 1e-8
        if not sel.any():
            return
        pts = xyz[sel].T
        grad = []
        for vec in np.eye(3) * .0001:
            grad.append((offset(*(pts+vec[:,None])) - offset(*(pts-vec[:,None]))) / .0002)
        dx,dy,dz = grad
        assert (1+dx).min() > .1
        for i in [20, 24]:
            m = np.ndarray((len(v),3),"u1",buffer=s["b"],offset=s["k"]+i,strides=(s["stride"],1))
            q = m[sel].astype(float) - 128
            if i==20:
                q[:,0] /= 1+dx
                q[:,1] -= dy*q[:,0]
                q[:,2] -= dz*q[:,0]
            else:
                q[:,0] += dx*q[:,0] + dy*q[:,1] + dz*q[:,2]
            m[sel] = np.clip(np.rint(q*(127/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),.01))+128),0,255)
        v[sel,0] += d[sel]
        struct.pack_into("<6f", s["b"], envelope(s), *v.min(0), *v.max(0))

    return process(data, edit)
