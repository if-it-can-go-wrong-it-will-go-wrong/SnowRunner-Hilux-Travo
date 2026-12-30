"""Windows installer for Hilux Travo. Works only on the two known mod archives."""

import argparse
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import BadZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from package import (
    BASE,
    MANIFESTS,
    MOD_ID,
    PAKS,
    RELEASE,
    build,
    check_archive,
    check_base,
    ensure,
    fingerprints,
    sha,
)


def documents():
    if os.name == "nt":
        buf = ctypes.create_unicode_buffer(32768)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
            return Path(buf.value)
    return Path.home() / "Documents"


def location():
    return documents() / "My Games" / "SnowRunner" / "base" / "Mods" / ".modio" / "mods" / MOD_ID


def backup_path():
    return (
        Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local/share"))
        / "HiluxTravo"
        / "5.12"
        / MOD_ID
    )


def game_closed():
    ensure(
        os.name == "nt",
        "Use Windows for install and restore. The check and build commands also work on other systems.",
    )
    exe = Path(os.environ["SystemRoot"]) / "System32/tasklist.exe"
    output = subprocess.check_output(
        [str(exe), "/FI", "IMAGENAME eq SnowRunner.exe", "/NH"], timeout=20
    )
    ensure(
        b"snowrunner.exe" not in output.lower(),
        "Close SnowRunner completely before installing or restoring.",
    )


def copy_pair(src, dst):
    for name in PAKS:
        shutil.copy2(src / name, dst / name)


def save_original(root, backup):
    check_base(root)
    if not backup.exists():
        backup.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=backup.parent) as tmp:
            new = Path(tmp) / "original"
            new.mkdir()
            copy_pair(root, new)
            check_base(new)
            new.rename(backup)
    check_base(backup)
    print("Verified backup:", backup)


def status(root, backup):
    current = fingerprints(root)
    if current == BASE:
        return "original"
    ensure(
        backup.is_dir(),
        "Unrecognized archives. Use clean Hilux 2026 v5.0.1 files. No usable backup found.",
    )
    check_base(backup)
    # A name-only update can share its entire texture archive with an older release.
    # Identify versions consistent with both archives, checking shared hashes once.
    candidates = set(MANIFESTS)
    for name in PAKS:
        if current[name] == BASE[name]:
            candidates.clear()
            continue
        for manifest in MANIFESTS.values():
            try:
                check_archive(name, backup / name, root / name, manifest)
            except ValueError:
                continue
            candidates.intersection_update(
                v for v, m in MANIFESTS.items() if m[name] == manifest[name]
            )
            break
        else:
            raise ValueError(f"Unrecognized contents in {name}. No changes made.")
    return next((v for v in MANIFESTS if v in candidates), "partial")


def commit(root, stage, previous, desired):
    """The two renames are independent. Retain the old pair until both are verified."""
    rollback = stage.parent / "previous"
    rollback.mkdir()
    copy_pair(root, rollback)
    ensure(fingerprints(rollback) == previous, "Files changed while preparing the installation.")
    ensure(fingerprints(stage) == desired, "Unexpected staging files.")
    game_closed()
    applied = []
    try:
        # Introduce textures before the new vehicle and remove them last.
        order = PAKS if desired == BASE else reversed(PAKS)
        for name in order:
            ensure(sha(root / name) == previous[name], "Mod updated while installing. Stopping.")
            os.replace(stage / name, root / name)
            applied.append(name)
        ensure(fingerprints(root) == desired, "Could not verify the installed archives.")
    except BaseException:
        for name in reversed(applied):
            if sha(root / name) == desired[name]:
                os.replace(rollback / name, root / name)
        raise


def change(action, root, backup):
    game_closed()
    ensure(root.name == MOD_ID, "Choose the 5690570 mod folder.")
    ensure(
        root != backup and root not in backup.parents,
        "Choose the subscription folder, not a backup.",
    )
    before = fingerprints(root)
    state = status(root, backup)
    if action == "install":
        if state == "installed":
            print(f"Hilux Camper {RELEASE} is already installed. No changes.")
            return
        ensure(
            state == "original" or state in MANIFESTS, "Incomplete installation. Use Restore first."
        )
        ensure(
            not (root.parent / "190003085" / "TravoCopy.pak").exists(),
            "A separate local Travo build is present. Do not mix the two installation methods.",
        )
        if state == "original":
            save_original(root, backup)
        else:
            check_base(backup)
    elif action == "restore":
        if state == "original":
            print("Clean original already present. No changes.")
            return
    else:
        raise ValueError("Unknown action")
    with tempfile.TemporaryDirectory(dir=root, prefix=".travo-") as tmp:
        stage = Path(tmp) / "next"
        stage.mkdir()
        if action == "install":
            desired = build(backup, stage)
        else:
            check_base(backup)
            copy_pair(backup, stage)
            desired = BASE
        commit(root, stage, before, desired)
    print(
        "Installed. Keep Hilux 2026 enabled and look under Scouts for Toyota Hilux Camper."
        if action == "install"
        else "Original Hilux 2026 restored and verified."
    )


def menu(root):
    print("Required: Hilux 2026 v5.0.1 by CarlosTrevino.")
    print("https://mod.io/g/snowrunner/m/prueba-para-las-personas")
    print("For personal use with an authorized installation. See NOTICE.md.")
    print("Only the local Hilux mod archives will change. Back up your save first.")
    print("Do not share generated files. Close the game before installing or restoring.")
    if not all((root / n).is_file() for n in PAKS):
        print("Cannot find the original at", root)
        where = (
            input("Paste the path to the downloaded 5690570 folder or press Enter to exit: ")
            .strip()
            .strip('"')
        )
        if not where:
            return
        root = Path(where).expanduser().resolve()
    print("\nHilux folder:", root)
    print("Backup folder:", backup_path())
    print(f"\n  1   Install or update Toyota Hilux Camper {RELEASE} alongside the original Hilux")
    print("  2   Check files without changing anything")
    print("  3   Restore original mod (sell Travo vehicles and parts in-game first)")
    print("  0   Exit")
    cmd = input("\nChoose an option: ").strip()
    if cmd == "2":
        print("Status:", status(root, backup_path()))
        return
    if cmd in ("1", "3"):
        if cmd == "1":
            print("This adds a second vehicle to Hilux2026.pak and adds textures to pc.pak.")
        if input("Continue? [y/N] ").strip().lower() == "y":
            change({"1": "install", "3": "restore"}[cmd], root, backup_path())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "action",
        choices=["menu", "check", "install", "restore", "build"],
        nargs="?",
        default="menu",
    )
    cli.add_argument("--mod", type=Path, help="Path to original 5690570 folder")
    cli.add_argument("--out", type=Path, help="New folder for build only")
    args = cli.parse_args()
    root = (args.mod or location()).expanduser().resolve()
    backup = backup_path().resolve()
    if args.action == "menu":
        menu(root)
    elif args.action == "check":
        print("Status:", status(root, backup))
    elif args.action == "build":
        check_base(root)
        ensure(args.out is not None, "Specify --out with a new directory outside the original mod.")
        out = args.out.resolve()
        ensure(root not in out.parents and not out.exists(), "Choose a new folder outside the mod.")
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            stage = Path(tmp) / "bundle"
            stage.mkdir()
            build(root, stage)
            stage.rename(out)
        print("Local build only. Original files unchanged.")
    else:
        change(args.action, root, backup)


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        BadZipFile,
        RuntimeError,
        ImportError,
        subprocess.SubprocessError,
        AssertionError,
        EOFError,
    ) as error:
        print(
            "Stopped:",
            str(error)
            or "An internal consistency check failed. Use the supported original and unmodified release kit.",
            file=sys.stderr,
        )
        sys.exit(1)
