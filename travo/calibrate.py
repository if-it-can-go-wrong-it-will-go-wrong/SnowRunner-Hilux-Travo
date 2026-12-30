"""Calibration for the Windows Hilux 2026 v5.0.1. All geometry is read locally."""

import copy
import math
import re
import struct
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import cockpit
import details
import expedition
import fitment
import glazing
import i18n
import numpy as np
import rig
import wells
from mesh import geom

DATA = Path(__file__).resolve().parent / "data"
title = "Toyota Hilux Camper"


def bounds(b):
    return np.array(struct.unpack_from("<6f", b, int.from_bytes(b[:4], "little") + 12)).reshape(
        2, 3
    )


def mesh(n):
    return z.read("prebuild/meshes/" + n)


def configure(donor):
    global z, bounds0, X, Y, Z, S, W, meshes, paths
    z = donor
    bounds0 = np.array(
        [
            bounds(mesh(n))
            for n in (
                "trucks_hilux",
                "trucks_mod_scout_tuning_parachoques_original",
                "trucks_mod_scout_tuning_cajon_original",
            )
        ]
    )
    X = 5.320 / (bounds0[:, 1, 0].max() - bounds0[:, 0, 0].min())
    Z = 1.885 / np.ptp(bounds0[2, :, 2])
    Y = (1.815 - 0.3876) / (2.29 - 0.450)
    S = np.array([X, Y, Z])
    W = np.array([2 / 2.54177, 2 / 2.54177, 0.265 / 0.3876 / 0.975045])
    meshes = {n.split("/")[-1] for n in z.namelist() if n.startswith("prebuild/meshes/")}
    paths = {}
    for m in meshes:
        for pref in ("trucks/mod_scout_tuning/", "trucks/arrows/", "wheels/", "wheel/", "trucks/"):
            if m.startswith(pref.replace("/", "_")):
                paths[m] = rename(pref + m[len(pref) :]).replace("/", "_")
                break


def fmt(n):
    return format(n, ".7g")


def loc(v):
    a = list(map(float, v.strip("()").split(";")))[:3]
    return "(" + "; ".join(fmt(n * s) for n, s in zip(a, S)) + ")"


def xml(n, buf):
    text = buf.decode("utf-8-sig")
    if n.endswith("parachoques_original.xml"):
        text = re.sub(r'(<Flare\b[^>]*?\bDir="[^"]+"[^>]*?)\s+Dir="[^"]+"', r"\1", text)
    root = ET.fromstring("<root>" + text + "</root>")
    for el in root.iter():
        at = el.attrib
        for key, val in list(at.items()):
            if (
                key
                in "Pos Position InterestPosition Offset OffsetStep InitialOffset Center Origin Org SteeringWheelPos SensationMin SensationMax Min Max ViewPos ZoomViewPosOffset ViewPosOffset CenterOfMassOffset".split()
                and val.startswith("(")
            ):
                at[key] = loc(val)
            if (
                key in ("RackHalfSizeZ", "HalfSizeZ", "MinX", "MaxX", "HardpointY", "ClipOffset")
                or key == "Size"
                and not val.startswith("(")
            ):
                at[key] = fmt(
                    float(val) * (Z if key.endswith("Z") else Y if key == "HardpointY" else X)
                )
            if key == "Size" and val.startswith("("):
                at[key] = loc(val)
            if key in ("MinLimit", "MaxLimit") and at.get("Type") == "Prismatic":
                at[key] = fmt(float(val) * Y)
        if el.tag == "CameraPos":
            for key in ("Position", "InterestPosition"):
                v = list(map(float, at[key][1:-1].split(";")))
                v[0] += 5.735 * (1 - X)
                at[key] = "(" + "; ".join(map(fmt, v)) + ")"
        if el.tag == "Shaft":
            for key in ("SocketPointA", "SocketPointB"):
                at[key] = {
                    "Shaft1a": "ShaftL_In",
                    "Shaft1b": "ShaftL_Out",
                    "Shaft2a": "ShaftR_In",
                    "Shaft2b": "ShaftR_Out",
                }.get(at[key], at[key])
    if n.endswith("/hilux.xml"):
        truck = root.find("Truck")
        truck.find("./GameData/UiDesc").attrib.update(
            UiName=title,
            UiDesc="Local scale copy of Hilux 2026 by CarlosTrevino. Travo Overland 1GD-FTV 150 kW, 500 Nm, 6AT.",
        )
        truck.find("TruckData").set("TruckType", "SCOUT")
        for el in truck.findall(".//Wheel"):
            front = el.get("Location") == "front"
            el.set(
                "Pos",
                f"({1.755 * 3.085 / 3.755 - (0 if front else 3.085):.7f}; {0.45 * Y:.7f}; {0.765 if front else 0.7775})",
            )
            if front:
                el.attrib.update(Torque="full", SteeringAngle="34", SteeringCastor="5")
        td = truck.find("TruckData")
        for el in td.findall("CompatibleWheels"):
            td.remove(el)
        for size in (0.3876, 0.3937, 0.4191, 0.4445):
            for kind in ("wheels_scout1", "wheels_scout2"):
                ET.SubElement(td, "CompatibleWheels", Scale=str(size), Type=kind)
        td.find("SuspensionSocket").set("MaxWheelRadiusWithoutSuspension", "0.401")
        for e in truck.findall(".//AddonSockets"):
            if e.find("Socket").get("Names") in ("Cajon1", "Faro1"):
                e.set(
                    "DefaultAddon",
                    "cajon_original"
                    if e.find("Socket").get("Names") == "Cajon1"
                    else "faro_delantero_originales",
                )
        bodies = truck.findall(".//Body")
        for e, kg in zip(bodies[:2], ["1135", "820"]):
            e.attrib.update(Mass=kg, CenterOfMassOffset="(0.06; 0.28; 0)")
        assert sum(float(x.get("Mass")) for x in bodies) == 1990
    if "/wheels/" in n:
        root.find("TruckWheels").attrib.update(
            Radius="1", Width="0.68369", WidthRear="0.68369", DamageCapacity="60"
        )
        root.find(".//TruckTire").set("Mass", "40")
        root.find(".//WheelFriction").attrib.update(
            BodyFriction="1.5",
            BodyFrictionAsphalt="1.1",
            SubstanceFriction="0.65",
            UiName="UI_TIRE_TYPE_ALLTERRAIN_NAME",
        )
        root.find(".//TruckTire/GameData/UiDesc").attrib.update(
            UiName="Travo OE 31 R18", UiDesc="OE 265/60 R18 at factory scale"
        )
    if "/suspensions/" in n:
        for i, sus in enumerate(root.findall(".//SuspensionSet")):
            for el in sus.findall("Suspension"):
                front = el.get("WheelType") == "front"
                el.attrib.update(
                    Height=fmt((0.063 if front else 0.081) + [0, 0.05, 0.09][i]),
                    Strength=".032" if front else ".029",
                    Damping=".27" if front else ".31",
                    SuspensionMin="-0.155" if front else "-0.185",
                    BrokenSuspensionMax=".11",
                )
            sus.find("GameData/UiDesc").set(
                "UiName", ["Travo OE", "Travo +50 mm", "Travo +90 mm"][i]
            )
    if "/engines/" in n or "/gearboxes/" in n:
        group = root[0]
        for child in list(group)[1:]:
            group.remove(child)
        part = group[0]
        ui = part.find("GameData/UiDesc")
        if part.tag == "Engine":
            part.attrib.update(
                Torque="70000",
                FuelConsumption="1.85",
                EngineResponsiveness="0.24",
                DamagedMinTorqueMultiplier="0.45",
                DamagedMaxTorqueMultiplier="0.7",
            )
            ui.attrib.update(
                UiName="Toyota 1GD-FTV 2.8 D-4D", UiDesc="150 kW / 204 PS | 500 Nm at 1600-2800 rpm"
            )
        else:
            ratios = [3.6, 2.09, 1.488, 1, 0.687, 0.58]
            # Anchor first gear to the stock Scout boxes. Keep Toyota's spacing
            # between the six forward gears and reverse on both engine swaps.
            direct = 3.0 * ratios[0]
            gears = part.findall("Gear")
            assert len(gears) == 6
            for g, r in zip(gears, ratios):
                g.set("AngVel", fmt(direct / r))
            part.find("ReverseGear").set("AngVel", fmt(direct / 3.732))
            part.find("HighGear").set("AngVel", "8")
            part.find("GameData/GearboxParams").attrib.update(
                IsLowerMinusGearExists="true", IsLowerPlusGearExists="true"
            )
            ui.attrib.update(UiName="Toyota 6AT 4x4", UiDesc="Six speeds | Final drive 3.909")
    if "/winches/" in n:
        root.find(".//UiDesc").set("UiName", "Travo winch")
    return b"\r\n".join(ET.tostring(child, encoding="utf-8") for child in root)


def maps(s):
    return dict(
        AlbedoMap="trucks/" + s + "__d_a.tga",
        NormalMap="trucks/" + s + "__n_d.tga",
        ShadingMap="trucks/" + s + "__sh_d.tga",
    )


def header(buf, root):
    head = ET.tostring(root, encoding="utf-8") + b"\n\0"
    return struct.pack("<I", len(head)) + head + buf[4 + int.from_bytes(buf[:4], "little") :]


def coat(n, buf):
    data = rig.geom(buf, W if "/wheel" in n else S, rig=n.endswith("/trucks_hilux"))
    txt = data[4 : 4 + int.from_bytes(data[:4], "little")].rstrip(b"\0")
    root = ET.fromstring(txt)
    for s in root.findall(".//SocketPoint"):
        s.set("Pos", loc(s.get("Pos")))
    for s in root.findall("MaterialOverrides"):
        root.remove(s)
    overrides = ET.Element("MaterialOverrides")
    for mat in root.findall("Material"):
        name = mat.get("Name")
        if name.startswith("Carroceria"):
            mat.attrib.update(maps("trv_gloss"))
            for style in ("trv_gloss", "trv_poly"):
                ET.SubElement(
                    overrides,
                    "MaterialOverride",
                    Name=style,
                    TargetMaterialName=name,
                    TintMap="trucks/trv_tint__d.tga",
                    TintMaskScale="1.0",
                    **maps(style),
                )
        if name == "NegroPantalla":
            mat.attrib.pop("NormalMap", None)
            mat.attrib.update(
                AlbedoMap="trucks/trvscreen__d_a.tga", EmissiveMap="trucks/trvscreen__em_d.tga"
            )
    if len(overrides):
        root.insert(0, overrides)
    return header(data, root)


def at_rim(radius):
    # millimetres. Outboard face is -Z in the wheel resource
    groups = [[] for _ in range(5)]

    def point(r, a, z):
        return np.array([r * math.cos(a), r * math.sin(a), z])

    def tri(m, a, b, c):
        groups[m].append((a, b, c))

    def quad(m, a, b, c, d):
        tri(m, a, b, c)
        tri(m, a, c, d)

    def lathe(profile, segments=72, center=np.zeros(3)):
        for k in range(segments):
            t = k * math.tau / segments
            u = (k + 1) * math.tau / segments
            for (r, z, m), (s, h, _) in zip(profile, profile[1:]):
                quad(
                    m,
                    point(r, t, z) + center,
                    point(s, t, h) + center,
                    point(s, u, h) + center,
                    point(r, u, z) + center,
                )

    lathe(
        [
            (215.9, -127, 0),
            (225, -130, 1),
            (227, -135, 1),
            (226, -138, 1),
            (218, -139, 1),
            (215, -138, 0),
            (210, -133, 0),
            (205, -91, 3),
            (200, -62, 0),
            (200, 114, 0),
            (207, 134, 3),
            (223, 134, 3),
            (224, 128, 3),
            (215.9, 127, 3),
            (215.9, -127, 0),
        ]
    )
    lathe(
        [
            (76, -55, 0),
            (82, -64, 0),
            (82, -92, 0),
            (72, -98, 3),
            (41, -99, 1),
            (37, -109, 4),
            (34, -114, 2),
            (0.1, -114, 2),
            (0.1, -55, 0),
            (76, -55, 0),
        ]
    )
    for k in range(6):
        angle = k * math.pi / 3
        p = point(62, angle + math.pi / 6, 0)
        lathe(
            [
                (15, -96, 0),
                (15, -102, 3),
                (10, -105, 2),
                (10, -115, 2),
                (8, -117, 2),
                (0.1, -117, 2),
            ],
            6,
            p,
        )
        for sign in (-1, 1):

            def vertex(x, y, z):
                return point(x, angle, z) + point(y * sign, angle + math.pi / 2, 0)

            rows = []
            for x, inner, outer, z in [
                (30, -0.3, 25, -105),
                (45, -0.3, 21, -106),
                (60, -0.3, 22, -109),
                (78, -0.3, 27, -113),
                (90, -0.3, 32, -116),
                (99, 2, 37, -120),
                (111, 12, 43, -125),
                (130, 24, 51, -130),
                (164, 42, 66, -135),
                (191, 55, 78, -136),
                (200, 58, 81, -136),
                (207, 55, 83, -134),
            ]:
                rows.append(
                    [
                        vertex(x, y, z + h)
                        for y, h in [
                            (inner, 2),
                            (inner + 1, 0),
                            (outer - 1, 0),
                            (outer, 2),
                            (outer, 27),
                            (inner, 27),
                        ]
                    ]
                )
            for a, b in zip(rows, rows[1:]):
                for i in range(6):
                    j = (i + 1) % 6
                    pts = [a[i], a[j], b[j], b[i]]
                    quad(
                        1 if i == 1 else 2 if i in (0, 2) else 0, *(pts if sign > 0 else pts[::-1])
                    )
    b = mesh("wheels_Rin1")
    hd = bytearray(b[:2830])
    v = bytearray()
    coords = []
    nt = 0
    for i, group in enumerate(groups):
        struct.pack_into("<5I", hd, 2686 + i * 20, i, nt, len(group), nt * 3, len(group) * 3)
        for pts in group:
            a, b1, c = pts
            t = b1 - a
            n = np.cross(t, c - a)

            def pack(q):
                return np.uint8(np.clip(np.rint(q * 127 / np.linalg.norm(q) + 128), 0, 255))

            no = pack(n)
            tan = pack(t)
            for p in pts:
                xyz = p / (1000 * radius)
                coords.append(xyz)
                v += struct.pack(
                    "<5f8B", *xyz, 0.5 + p[0] / 500, 0.5 + p[1] / 500, *no, 255, *tan, 255
                )
            nt += 1
    nv = nt * 3
    assert nv < 65536
    for k in [2388 + 12, 2658]:
        struct.pack_into("<6f", hd, k, *np.min(coords, 0), *np.max(coords, 0))
    struct.pack_into("<2I", hd, 2388 + 121, nv, nt)
    tail = (
        struct.pack("<IIIffII", 0, 0, 1, 1.0, 1.0, 1, nv)
        + np.arange(nv, dtype="<u4").tobytes()
        + bytes([128]) * nv
        + b"\0"
    )
    raw = hd + v + np.arange(nv, dtype="<u2").tobytes() + bytes(4) + tail
    assert geom(raw, 1.0) == raw
    return raw


def at_tire(radius, oe=False):
    b = bytearray(mesh("wheels_Caucho1"))
    a = np.ndarray((54402, 3), "<f4", buffer=b, offset=751, strides=(32, 4))
    a[:, :2] -= [-0.00046, 0.000303]
    r = np.linalg.norm(a[:, :2], axis=1)
    seat = (0.2286 if oe else 0.2159) / radius
    a[:, :2] *= (
        np.interp(
            r, [0.6109, 0.71, 0.86, 1.08, 1.275], [seat, seat + 0.05, seat + 0.121, 0.848, 1.0]
        )
        / r
    )[:, None]
    a[:, :2] *= np.interp(r, [1.08, 1.2709], [1, 1.00322])[:, None]
    a[:, 2] -= 0.017
    a[:, 2] *= (
        np.interp(
            r,
            [0.6109, 0.71, 0.86, 1.275],
            [0.127 / 0.356, 0.136 / 0.38, 0.1575 / 0.4875, 0.1575 / 0.4875],
        )
        / radius
    )
    if oe:
        a[:, 2] *= 0.265 / 0.315
    elif radius < 0.43:
        a[:, 2] *= 0.285 / 0.315
    for k in (int.from_bytes(b[:4], "little") + 12, 751 - 52 - 24 - 24):
        struct.pack_into("<6f", b, k, *a.min(0), *a.max(0))
    assert geom(b, 1.0) == b
    return b


def wheels(dst):
    expedition.write(dst, mesh)
    for inch in (33, 35, 37):
        radius = inch * 0.0127
        stem = "trv_at" + str(inch)
        width = 0.285 if inch == 33 else 0.315
        scale = {33: 0.4191, 35: 0.4445, 37: 0.47}[inch]
        rim = at_rim(scale) if inch > 33 else geom(at_rim(scale), [1, 1, 0.9])
        tire = at_tire(radius)
        rim = rim.replace(b"Rin1\0", ("R" + str(inch) + "x").encode() + b"\0")
        tire = tire.replace(b"Caucho1\0", ("Tyre" + str(inch) + "x").encode() + b"\0")
        tire = geom(tire, radius / scale)
        for prefix in ["wheel_", "wheels_"]:
            dst.writestr("prebuild/meshes/" + prefix + stem + "_rim", rim)
            dst.writestr("prebuild/meshes/" + prefix + stem + "_tire", tire)
        tireid = "trv_caucho1" if inch == 35 else stem + "_tire"
        rimid = "trv_rin1" if inch in (33, 35) else stem + "_rim"

        dst.writestr(
            "classes/wheels/" + stem + ".xml",
            f'''<TruckWheels DamageCapacity="80" Radius="1" Width="{width / scale:.6f}" WidthRear="{width / scale:.6f}">
  <TruckTires><TruckTire Mesh="wheels/{stem}_tire" Name="{tireid}" RearMassScale="1" Mass="55"><GameData Price="2200" UnlockByExploration="false" UnlockByRank="1"><UiDesc UiDesc="{int(round(width * 1000))} mm | Arctic Trucks 17x{9 if inch == 33 else 10}" UiName="Travo AT{inch} R17"/></GameData><WheelSoftness RadiusOffset=".025" SoftForceScale=".26"/><WheelFriction BodyFriction="1.65" BodyFrictionAsphalt="1.12" SubstanceFriction=".77" UiName="UI_TIRE_TYPE_ALLTERRAIN_NAME"/></TruckTire></TruckTires>
  <TruckRims><TruckRim Mesh="wheels/{stem}_rim" Name="{rimid}"><GameData><UiDesc UiName="AT{inch} 17x{9 if inch == 33 else 10}" UiDesc="Arctic Trucks | 17 inch"/></GameData></TruckRim></TruckRims></TruckWheels>''',
        )


def private(s):
    return "trv_" + s.lower()


def rename(m):
    for prefix in ("trucks/mod_scout_tuning/", "trucks/arrows/", "wheels/", "wheel/", "trucks/"):
        if m.startswith(prefix) and m.replace("/", "_") in meshes:
            return prefix + private(m[len(prefix) :])
    return m


def tune(n, data):
    root = ET.fromstring(b"<wrap>" + xml(n, data) + b"</wrap>")
    for e in root.iter():
        at = e.attrib
        for k in (
            "Default",
            "DefaultWheelType",
            "DefaultAddon",
            "DefaultRim",
            "DefaultTire",
            "Types",
        ):
            if k in at:
                at[k] = private(at[k])
        if "Name" in at and e.tag in (
            "TruckTire",
            "TruckRim",
            "Winch",
            "Engine",
            "Gearbox",
            "SuspensionSet",
        ):
            at["Name"] = private(at["Name"])
        if (
            e.tag
            in (
                "WinchUpgradeSocket",
                "EngineSocket",
                "SuspensionSocket",
                "GearboxSocket",
                "InstallSocket",
            )
            or e.tag == "CompatibleWheels"
            and at["Type"] == "wheels_scout1"
        ):
            at["Type"] = private(at["Type"])
        if e.tag == "Socket":
            at["Names"] = "ScoutTrailer" if at["Names"] == "ScautTrailer" else private(at["Names"])
        if "Mesh" in at:
            at["Mesh"] = rename(at["Mesh"])
        if at.get("ParentFrame") == "BoneCabin_cdt":
            at["ParentFrame"] = "BoneBody_cdt"
        if e.tag == "Wheel":
            at.pop("ParentFrame", None)
            if at["Location"] == "front":
                at.update(SteeringJointOffset="0.092", Torque="connectable")
            at["ConnectedToHandbrake"] = "true"
        if e.tag == "SteeringRack":
            at["RackHalfSizeZ"] = "0.673"
        if e.tag == "WheelSoftness":
            at.update(RadiusOffset="0.022", SoftForceScale="0.29")
        if e.tag == "Suspension" and "WheelType" in at:
            front = at["WheelType"] == "front"
            if not front:
                at["Height"] = format(float(at["Height"]) - 0.018, ".3f")
            at.update(
                Strength=".032" if front else ".066",
                Damping=".22" if front else ".39",
                SuspensionMin="-.26" if front else "-.29",
            )
        if e.tag == "Driver":
            at.update(Pos="(0.119; 0.762; -0.3753)", SteeringWheelPos="(0.491; 1.2683; -0.3753)")
        if e.tag == "Cockpit":
            at["ViewPos"] = "(-0.06473; 1.48016; -0.37643)"
        if "Name" in at and e.tag == "Gearbox":
            e.find(".//UiDesc").set("UiName", "UI_TRV_6AT")
    if "/engines/" in n:
        eng = root[0][0]
        # Limit the initial increase in wheel speed without cutting towing torque.
        eng.attrib.update(BrakesDelay="0", MaxDeltaAngVel="0.008")
        alt = copy.deepcopy(eng)
        alt.attrib.update(
            Name="trv_24", Torque="56000", EngineResponsiveness="0.21", FuelConsumption="1.62"
        )
        alt.find(".//UiDesc").attrib.update(
            UiName="Toyota 2GD-FTV 2.4 D-4D", UiDesc="110 kW / 150 PS | 400 Nm"
        )
        alt.find("GameData").set("Price", "1800")
        root[0].append(alt)
    if n.endswith("/hilux.xml"):
        td = root.find("Truck/TruckData")
        td.set("EngineIconScale", "1.0")
        for area in td.iter("DamageArea"):
            if area.get("Type") == "Engine":
                area.attrib.update(Min="(1.035; 0.62; -0.32)", Max="(1.845; 1.21; 0.32)")
                area.attrib.pop("ParentFrame", None)
        td.find("Steam").set("Origin", "(1.44; 1.12; 0)")
        td.find("SuspensionSocket").set("MaxWheelRadiusWithoutSuspension", "0.3565")
        for wh in td.findall("CompatibleWheels"):
            if wh.get("Type") == "trv_wheels_scout1":
                if wh.get("Scale") == "0.3937":
                    td.remove(wh)
                elif wh.get("Scale") != "0.3876":
                    wh.set("Type", "trv_at" + str(round(float(wh.get("Scale")) / 0.0127)))
        cam = root.find('.//CameraPos[@Name="addon_2"]')
        cam.attrib.update(
            InterestPosition="(4.62; 1.24; 0)", Position="(0.60; 2.67; -7.08)", FOV="32.0"
        )
        for wheel in ("trv_at37", "wheels_scout2"):
            ET.SubElement(td, "CompatibleWheels", Scale="0.47", Type=wheel)
        ET.SubElement(td, "CompatibleWheels", Type=expedition.PART)
        ET.SubElement(td, "CompatibleWheels", Scale="0.4953", Type="wheels_scout2")
        expedition.fit(td)
        body = root.find(".//PhysicsModel/Body")
        for el in list(root.iter()):
            for sub in list(el):
                if sub.tag == "Body" and sub.get("ModelFrame") == "BoneBody_cdt":
                    el.remove(sub)
        td.find("SuspensionSocket").attrib.pop("HardpointY", None)
        body.attrib.update(Mass="1070", CenterOfMassOffset="(0.13; 0.06; 0)")
        cabin = body.find("Body")
        cabin.attrib.update(
            ModelFrame="BoneBody_cdt", Mass="920", CenterOfMassOffset="(0.06; -0.22; 0)"
        )
        cabin.find("Constraint").set("Type", "Fixed")
        board = root.find(".//Dashboard")
        board.clear()
        for typ, sz, offset in [("speed", 160, 0.101), ("fuel", 1, -0.101)]:
            ET.SubElement(
                board,
                "Gauge",
                Damping="0.9",
                Dir="(-0.96; 0.29; 0)",
                InputRange=f"(0;{sz})",
                InputType=typ,
                Mesh=rename("trucks/arrows/mod_scout_arrow_02"),
                Org=f"(.742; 1.269; {(-0.43836 + offset) * Z:.6f})",
                OutputAngles="(-130;130)",
            )
        transfer = ET.SubElement(
            root.find("Truck/GameData"), "AddonSockets", DefaultAddon="trv_4wd"
        )
        ET.SubElement(
            transfer,
            "Socket",
            Names="trv_transfer",
            ParentFrame="BoneCabin_cdt",
            Offset="(0; 0; 0)",
        )
        rack = ET.SubElement(root.find("Truck/GameData"), "AddonSockets")
        ET.SubElement(
            rack,
            "Socket",
            Names="trv_pop",
            ParentFrame="BoneCabin_cdt",
            NamesBlock="trv_tapacajon1, trv_rack1, trv_antivuelco1, trv_pinpina1",
        )
        for el in root.findall(".//Socket"):
            if el.get("ParentFrame") == "BoneCabin_cdt":
                el.set("ParentFrame", "BoneBody_cdt")
            if el.get("Names") in [
                "trv_tapacajon1",
                "trv_rack1",
                "trv_antivuelco1",
                "trv_pinpina1",
            ]:
                el.set("NamesBlock", "trv_pop")
    return b"\n".join(ET.tostring(e, encoding="utf-8") for e in root)


def palette():
    root = ET.Element("TruckSet")
    t = ET.SubElement(root, "Truck", Name="travo_copy")
    for i, rgb in enumerate([(236, 235, 229), (137, 143, 141), (177, 152, 74), (10, 11, 13)] * 2):
        c = "g(%d; %d; %d)" % rgb
        ET.SubElement(
            t,
            "CustomizationPreset",
            Id=str(i),
            MaterialOverrideName="trv_gloss" if i < 4 else "trv_poly",
            TintColor1=c,
            TintColor2=c,
            TintColor3=c,
            IsSpecialSkin="true" if i >= 4 else "false",
        )
    return ET.tostring(root)


# Names unique to this local truck. Do not silently override other Scout-mod textures.
image_names = {
    "modScoutLogo80": "trv26_camper_brand",
    "modScoutmchr": "trv26_camper_mini",
    "shopImgModScout": "trv26_camper_shop",
}
renames = {"ui/textures/" + a + ".png": "ui/textures/" + b + ".png" for a, b in image_names.items()}


def truck_edits(buf):
    for orig, new in image_names.items():
        key = b'="' + orig.encode() + b'"'
        assert buf.count(key) == 1
        buf = buf.replace(key, b'="' + new.encode() + b'"')
    # SnowRunner draws its animated engine at the positional sound emitter.
    # Centre the small engine mesh on the damage box, allowing for the mesh origin.
    orig = b'Origin="(0.809183; 0.6981848; 0)"'
    assert buf.count(orig) == 1
    return buf.replace(orig, b'Origin="(1.39; 0.924; 0)"')


def conversion(donor):
    """Yield additional entries only. Retain the source truck under its own name."""
    configure(donor)
    cache = BytesIO()
    with ZipFile(cache, "w") as dst:
        for n in z.namelist():
            if "rear_bumper_default" in n or n.startswith(("texts/", "ui/")):
                continue
            data = z.read(n)
            if n.startswith("prebuild/meshes/"):
                if n.endswith("_Rin1"):
                    data = geom(data, [0.2397 / 0.6545261 / 0.3876] * 2 + [W[2]])
                elif n.endswith("_Caucho1"):
                    data = at_tire(0.3876, True)
                else:
                    data = coat(n, data)
                n = "prebuild/meshes/" + paths[n.split("/")[-1]]
            if n.endswith(".xml"):
                data = palette() if "customization_presets/" in n else tune(n, data)
                n = (
                    n.rsplit("/", 1)[0]
                    + "/"
                    + ("travo_copy" if n.endswith("/hilux.xml") else private(Path(n).stem))
                    + ".xml"
                )
            dst.writestr(n, data)

        wheels(dst)
    with ZipFile(cache) as interim:
        changes = cockpit.create(interim)
        changes[cockpit.truckpath] = truck_edits(changes[cockpit.truckpath])
        cab = details.patch(expedition.clearance(changes[cockpit.bodypath], body=True), wells.liner(True))
        for part in ("parachoques_original", "bumper2"):
            name = fitment.TUNE + part
            changes[name] = expedition.clearance(interim.read(name))
        changes.update(fitment.create(interim, cab))
        tub = fitment.TUNE + fitment.BED
        changes[tub] = wells.bed(changes[tub])
        changes[cockpit.truckpath] = glazing.view(changes[cockpit.truckpath])
        changes[cockpit.bodypath] = wells.truck(glazing.convert(changes[cockpit.bodypath]))
        assert changes.keys() <= set(interim.namelist())
        for n in interim.namelist():
            buf = changes[n] if n in changes else interim.read(n)
            yield n, i18n.convert(n, buf) if n.endswith(".xml") else buf
    for tp in ["03", "07"]:
        key = "trucks_trv_tp" + tp
        yield "prebuild/meshes/" + key, (DATA / (key + ".mesh")).read_bytes()
    for file in sorted(DATA.glob("*.xml")):
        yield "classes/trucks/mod_scout_tuning/" + file.name, file.read_bytes()
    for filename in renames.values():
        yield filename, (DATA / Path(filename).name).read_bytes()
    yield from i18n.files().items()


def colours(donor):
    """Create new texture entries using the installed mod's local PCT container format."""
    import zlib

    path = "prebuild/textures/pct/trucks_"
    yield from glazing.textures(donor)
    yield from wells.textures(donor)
    yield from expedition.textures(donor)
    template = donor.read(path + "NegroPantalla__d_a.pct")
    assert len(template) == 1398286 and template[38] == 51
    for file in sorted(DATA.glob("*.bc7z")):
        pixels = zlib.decompress(file.read_bytes())
        assert len(pixels) == 1398128
        names = [file.stem]
        if file.stem == "trvscreen__d_a":
            names.append("trvscreen__em_d")
        for stem in names:
            yield path + stem + ".pct", template[:152] + pixels + template[-6:]
