"""Exercise installation and recovery on temporary copies. Needs the original PC mod."""

import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "travo"))
import install
from package import PAKS, check_base, fingerprints


def validate(root):
    with zipfile.ZipFile(root / "Hilux2026.pak") as z:

        def xml(path):
            return ET.fromstring(
                b"<wrap>" + z.read("classes/" + path + ".xml") + b"</wrap>"
            )

        assert "classes/trucks/hilux.xml" in z.namelist()
        tr = xml("trucks/travo_copy")
        assert tr.find(".//TruckData").get("TruckType") == "SCOUT"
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
        "PASS: both trucks, 4 campers, 3 suspensions, 5 tyre sizes, 8 paints, 2 languages, reinstall, rollback, restore and unknown file refusal."
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Test with assertions enabled.")
    exercise(Path(sys.argv[1]) if len(sys.argv) > 1 else install.location())
