"""Hilux MY26 calibration in game coordinates. File units are metres.
Keep the chassis, both axle centres, bumper, undertray and wheel arch clearances.
"""

import struct
import xml.etree.ElementTree as ET

import numpy as np
from components import process
from helpers import vector

BODY = "prebuild/meshes/trucks_trv_hilux"
TUNE = "prebuild/meshes/trucks_mod_scout_tuning_trv_"
BED_XML = "classes/trucks/mod_scout_tuning/trv_cajon_original.xml"
BED = "cajon_original"
DECK = (
    "antivuelco_original",
    "altivuelco_original",
    "tapacajon",
    "emblema1",
    "emblema2",
    "emblema_latearales_cajon",
)
ROOF = ("rack", "pinpinas")
INTAKE = ("snorkel", "snorkelhilux")
CAB = 0.00916354
TRAY = -0.0355
names = [TUNE + n for n in (BED,) + DECK + ROOF + INTAKE]


def ease(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tub(x, y, z):
    # Preserve the openings and the tub wheel wells, easing into the new sill line.
    over = (
        ease(abs(z), 0.519, 0.548) * ease(abs(x + 1.6431425), 0.624, 0.529) * ease(y, 1.226, 1.078)
    )
    return TRAY * ease(y, 0.676, 0.796) * (1 - over)


def top(y):
    return CAB * ease(y, 1.35, 1.70)


def point(p):
    return np.fromstring(p[1:-1], dtype=float, sep=";")


def flares(buf):
    t = ET.fromstring(buf)
    for v in t.findall(".//*[@Pos]"):
        pos = point(v.get("Pos"))
        pos[1] += tub(*pos)
        v.set("Pos", vector(pos))
    return ET.tostring(t, encoding="utf-8")


def envelope(s):
    if s["bones"]:
        return s["substart"] + s["ns"] * 20 + sum(s["nums"]) * 4 + 2 * s["bones"]
    return s["substart"] - 28


def transform(buf, part):
    def edit(s):
        v = s["verts"]
        x, y, z = v.T
        # The unskinned accessories are parented directly to a single, static root.
        if part in DECK + ROOF:
            assert not s["bones"] and s["parent"] == 0
            dy = TRAY if part in DECK else CAB
            s["pos"][1] += dy
            if s["j"] == 1:
                s["bounds"][:, 1] += dy
            return
        if s["stride"] < 28 or s["node"].lower().startswith("cdt_"):
            return
        if part == BED:
            dy = tub(x, y, z)
        elif part in INTAKE:
            dy = top(y + s["pos"][1])
        else:
            if not s["bones"]:
                return
            dy = top(y)
        if not np.any(abs(dy) > 0):
            return
        # Apply the inverse transpose of the local deformation to smooth normals.
        eps = 0.0001
        if part == BED:
            dx = (tub(x + eps, y, z) - tub(x - eps, y, z)) / (2 * eps)
            dz = (tub(x, y, z + eps) - tub(x, y, z - eps)) / (2 * eps)
            grad = (tub(x, y + eps, z) - tub(x, y - eps, z)) / (2 * eps)
        else:
            yw = y + (s["pos"][1] if part in INTAKE else 0)
            dx = dz = 0
            grad = (top(yw + eps) - top(yw - eps)) / (2 * eps)
        assert (1 + grad).min() > 0.4
        sel = abs(grad) + abs(dx) + abs(dz) > 1e-5
        for a in (20, 24):
            m = np.ndarray(
                (s["nv"], 3), "u1", buffer=s["b"], offset=s["k"] + a, strides=(s["stride"], 1)
            )
            q = m.astype(float) - 128
            if a == 20:
                q[:, 1] /= 1 + grad
                q[:, 0] -= dx * q[:, 1]
                q[:, 2] -= dz * q[:, 1]
            else:
                q[:, 1] += q[:, 0] * dx + q[:, 1] * grad + q[:, 2] * dz
            q = q[sel]
            m[sel] = np.clip(
                np.rint(
                    q * 127 / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 0.00001) + 128
                ),
                0,
                255,
            )
        y += dy
        struct.pack_into("<6f", s["b"], envelope(s), *v.min(0), *v.max(0))

    fixed = bytearray(process(buf, edit))
    if part not in DECK + ROOF:
        k = 12 + int.from_bytes(fixed[:4], "little")
        bb = np.frombuffer(fixed, "<f4", count=6, offset=k)
        bb[4] += TRAY if part == BED else CAB
    return bytes(fixed)


def create(z, cab):
    changes = {BODY: transform(cab, "cab"), BED_XML: flares(z.read(BED_XML))}
    for n in names:
        changes[n] = transform(z.read(n), n[len(TUNE) :])
    return changes
