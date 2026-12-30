"""Exercise installation and recovery on temporary copies. Needs the original PC mod."""

import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "travo"))
import install
import wells
from components import geometry, process, stream
import numpy as np
from package import PAKS, check_base, fingerprints


def drivetrain(xml):
    motors = xml("engines/trv_engines_hilux").findall(".//Engine")
    assert {e.get("Name"): int(e.get("Torque")) for e in motors} == {
        "trv_24": 56000, "trv_mod_scout_engine_0": 70000
    }
    assert all(float(e.get("MaxDeltaAngVel")) == .008 for e in motors)
    gearbox = xml("gearboxes/trv_gearboxes_hl").find(".//Gearbox")
    assert gearbox.get("Name") == "trv_g_mod_scout_default"
    speeds = [float(g.get("AngVel")) for g in gearbox.findall("Gear")]
    ratios = [3.600, 2.090, 1.488, 1.000, 0.687, 0.580]
    np.testing.assert_allclose(np.multiply(speeds, ratios), 10.8, rtol=1e-6)
    assert speeds[0] == 3 and speeds[-1] < 20
    assert abs(float(gearbox.find("ReverseGear").get("AngVel")) * 3.732 - 10.8) < .00001
    assert float(gearbox.find("HighGear").get("AngVel")) == 8
    params = gearbox.find("GameData/GearboxParams")
    for mode in ("Lower", "LowerMinus", "LowerPlus", "High"):
        assert params.get("Is" + mode + "GearExists") == "true"


def check_rear_opening(panels):
    """Test back-face culled views through both original gaps, from below and outside."""
    for sign in (-1, 1):
        triangles = panels[sign * panels[:, :, 2].mean(1) > 0].astype(float)
        for axis, facing, samples in (
            (2, 1, np.linspace(.5611, .6705, 17) * sign),
            (1, sign, np.linspace(.664, .789, 13)),
        ):
            a, b, c = triangles[:, :, [0, axis]].transpose(1, 0, 2)
            u, v = b - a, c - a
            det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
            use = det * facing > 1e-10
            u, v, det = u[use], v[use], det[use]
            x, y = np.meshgrid(np.linspace(-1.9415, -1.3435, 26), samples)
            dx, dy = x.reshape(-1, 1) - a[use, 0], y.reshape(-1, 1) - a[use, 1]
            s = (dx * v[:, 1] - dy * v[:, 0]) / det
            t = (dy * u[:, 0] - dx * u[:, 1]) / det
            hit = (s >= 0) & (t >= 0) & (s + t <= 1)
            assert hit.any(axis=1).all()
            if axis == 1:
                # The outer ends of the bed brackets reach 559 mm from centre.
                z = sign * triangles[use, :, 2].T
                depth = z[0] + s * (z[1] - z[0]) + t * (z[2] - z[0])
                brackets = (np.abs(x + 1.643) < .185) & (y >= .75)
                assert (depth[brackets.ravel()][hit[brackets.ravel()]] > .563).all()


def wheel_wells(data, front, textures):
    size = int.from_bytes(data[:4], "little")
    header = ET.fromstring(data[4 : 3 + size])
    mats = {m.get("Name"): m for m in header.findall("Material")}
    found = []

    def inspect(s):
        if s["node"] in ("SSVJ", "SSVJ.001"):
            assert s["mats"][1] == "TrvBrakeDiscMetal"
            assert s["mats"][-1] == "TrvCaliperRed"
            found.append(s["node"])
        if "TrvTub" not in s["mats"]:
            return
        found.append("TrvTub")
        v, _, index = geometry(s)
        for _, name, a, count, lo, num in stream(s):
            ids = index[a : a + count]
            assert ids.min() >= lo and ids.max() < lo + num and name in mats
        expected = wells.liner(front)
        p = v[index[-len(expected):]]
        np.testing.assert_allclose(p, expected, atol=1e-6)
        if not front:
            check_rear_opening(p)
        normals = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        assert np.min(np.linalg.norm(normals, axis=1)) > 1e-6
        mid = len(p) // 2
        np.testing.assert_allclose(p[:mid, [0, 2, 1]] * [1, 1, -1], p[mid:], atol=1e-6)

    assert process(data, inspect) == data
    assert found == (["TrvTub", "SSVJ", "SSVJ.001"] if front else ["TrvTub"])
    for key in (["TrvTub", "TrvBrakeDiscMetal", "TrvCaliperRed"] if front else ["TrvTub"]):
        material = mats[key]
        assert material.get("EmissiveMap") is None
        for channel in ("AlbedoMap", "ShadingMap", "NormalMap"):
            if channel in material.attrib:
                path = material.get(channel).replace("/", "_").replace(".tga", ".pct")
                assert "prebuild/textures/pct/" + path in textures.namelist()


def validate(root):
    with zipfile.ZipFile(root / "Hilux2026.pak") as z:

        def xml(path):
            return ET.fromstring(
                b"<wrap>" + z.read("classes/" + path + ".xml") + b"</wrap>"
            )

        assert "classes/trucks/hilux.xml" in z.namelist()
        tr = xml("trucks/travo_copy")
        assert tr.find(".//TruckData").get("TruckType") == "SCOUT"
        drivetrain(xml)
        assert tr.find(".//UiDesc").get("UiName") == "UI_TRVC_HILUX"
        shell = z.read("prebuild/meshes/trucks_trv_hilux")
        assert shell.count(b"mesh__windshield\0") == 1
        size = int.from_bytes(shell[:4], "little")
        body = ET.fromstring(shell[4 : 3 + size])
        window = body.find("./Material[@Name='Glasss']")
        camera = tr.find(".//Camera/Cockpit")
        assert camera.get("WindshieldDiffuseTexture") == window.get("AlbedoMap")
        assert camera.get("WindshieldShadingTexture") == window.get("ShadingMap")
        with zipfile.ZipFile(root / "pc.pak") as textures:
            wheel_wells(shell, True, textures)
            bed = z.read("prebuild/meshes/trucks_mod_scout_tuning_trv_cajon_original")
            wheel_wells(bed, False, textures)
            for key in ("AlbedoMap", "ShadingMap"):
                name = window.get(key).replace("/", "_").replace(".tga", ".pct")
                assert "prebuild/textures/pct/" + name in textures.namelist()
        front, _, rear, _ = tr.findall(".//Wheel")
        x = lambda wheel: float(wheel.get("Pos")[1:].split(";")[0])
        assert abs(x(front) - x(rear) - 3.085) < 1e-6
        kinds = {
            w.get("Type"): float(w.get("Scale"))
            for w in tr.findall(".//CompatibleWheels")
            if w.get("Type").startswith("trv_")
        }
        assert len(kinds) == 5
        base = float(
            tr.find(".//SuspensionSocket").get("MaxWheelRadiusWithoutSuspension")
        )
        lifts = xml("suspensions/trv_s_mod_scout").findall(".//SuspensionSet")
        assert len(lifts) == 3
        for lift, limit in zip(lifts, (33, 35, 39)):
            allowed = base + min(
                float(s.get("Height")) for s in lift.findall("Suspension")
            )
            assert sorted(
                round(r / 0.0127) for r in kinds.values() if r <= allowed
            ) == list(range(31, limit + 1, 2))
        for code in ("03", "07"):
            for kg in (450, 800):
                addon = xml("trucks/mod_scout_tuning/trv_tp" + code + "_" + str(kg))
                assert sum(int(el.get("Mass")) for el in addon.findall(".//Body")) == kg
                group = addon.find(".//PoweredConstraints/Group")
                assert (
                    group.get("ExternalUi") == "true"
                    and len(group.findall("Constraint")) == 4
                )
                assert group.get("LocaleUid") == "UI_TRVC_TP" + code + "_ACTION"
                assert (
                    addon.find(".//RequiredAddon").get("Types") == "trv_cajon_original"
                )
        for lang in ("english", "russian"):
            words = z.read("texts/strings_" + lang + ".str").decode("utf-16")
            assert words.count("UI_TRVC_") == 88 and "UI_MOD_SCOUT_NAME" in words
            titles = [
                line.split(None, 1)[1]
                for line in words.splitlines()
                if line.startswith("UI_TRVC_HILUX\t")
            ]
            assert titles == ['"Toyota Hilux Camper"']
            assert "CarlosTrevino" in words
        assert (
            len(
                xml("customization_presets/trv_customization_preset").findall(
                    ".//CustomizationPreset"
                )
            )
            == 8
        )


def exercise(source):
    check_base(source)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()
        root = tmp / "Local test" / "5690570"
        backup = tmp / "Recovery" / "5690570"
        root.mkdir(parents=True)
        install.copy_pair(source, root)
        assert root != source.resolve()
        assert install.status(root, backup) == "original"
        with patch.object(install, "game_closed", return_value=None):
            install.change("install", root, backup)
            validate(root)
            check_base(backup)
            assert install.status(root, backup) == "installed"
            before = fingerprints(root)
            install.change("install", root, backup)
            assert fingerprints(root) == before

            rename = install.os.replace

            def fail_second(src, dst):
                if Path(src).parent.name == "next" and Path(dst).name == PAKS[1]:
                    raise OSError("Simulated second write failure")
                rename(src, dst)

            with patch.object(install.os, "replace", side_effect=fail_second):
                try:
                    install.change("restore", root, backup)
                except OSError as err:
                    assert "Simulated" in str(err)
                else:
                    raise AssertionError("Expected rollback")
            assert fingerprints(root) == before
            print("Rollback after second rename failure verified.")
            install.change("restore", root, backup)
            check_base(root)
            install.change("restore", root, backup)

            (root / PAKS[0]).write_bytes(b"unknown data")
            signature = fingerprints(root)
            for op in ("install", "restore"):
                try:
                    install.change(op, root, backup)
                except (ValueError, zipfile.BadZipFile):
                    pass
                else:
                    raise AssertionError("Unexpected archive accepted")
                assert fingerprints(root) == signature
    check_base(source)
    print(
        "PASS: both trucks, 2 diesels, 6AT, low ranges, wheel wells, brakes, 4 campers, "
        "3 suspensions, 5 tyre sizes, 8 paints, 2 languages, reinstall, rollback, restore "
        "and unknown file refusal."
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Test with assertions enabled.")
    exercise(Path(sys.argv[1]) if len(sys.argv) > 1 else install.location())
