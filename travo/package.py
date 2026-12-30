"""Build a second vehicle from a verified local subscription. No remote services."""

import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

KIT = Path(__file__).resolve().parent
REFERENCE = json.loads((KIT / "verified.json").read_text("utf-8"))
BASE = REFERENCE["base"]
ADDED = REFERENCE["added"]
RELEASE = REFERENCE["release"]
MANIFESTS = {"installed": ADDED}
for version, changes in REFERENCE["previous"].items():
    previous = {name: dict(entries) for name, entries in ADDED.items()}
    for archive, delta in changes.items():
        for member, old_sha in delta.items():
            if old_sha is None:
                del previous[archive][member]
            else:
                previous[archive][member] = old_sha
    MANIFESTS[version] = previous
PAKS = ("Hilux2026.pak", "pc.pak")
STRINGS = {"texts/strings_english.str", "texts/strings_russian.str"}
MOD_ID = "5690570"
if set(BASE) != set(PAKS) or set(ADDED) != set(PAKS):
    raise ValueError("Invalid archive manifest")


def ensure(test, message):
    if not test:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fingerprints(root):
    for name in PAKS:
        path = root / name
        ensure(path.is_file() and not path.is_symlink(), f"Expected regular file {path}")
    return {name: sha(root / name) for name in PAKS}


def check_base(root):
    ensure(
        fingerprints(root) == BASE,
        "Expected clean original Windows archives from Hilux 2026 v5.0.1. A custom build or another version was found.",
    )


def validate_files(name, entries, manifest=ADDED):
    expected = manifest[name]
    seen = set()
    for path, buf in entries:
        ensure(path in expected and path not in seen, f"Unexpected entry {path}")
        ensure(
            hashlib.sha256(buf).hexdigest() == expected[path],
            f"Verification failed for {path}. Try the portable runtime in Travo.cmd.",
        )
        seen.add(path)
        yield path, buf
    ensure(seen == set(expected), f"Missing entries in {name}")


def append_words(orig, extra):
    ensure(orig.startswith(b"\xff\xfe") and extra.startswith(b"\xff\xfe"), "Expected UTF-16LE")
    ensure(b"U\x00I\x00_\x00T\x00R\x00V\x00C\x00" not in orig, "String IDs already in use")
    ensure(orig.endswith("\r\n".encode("utf-16le")), "Unexpected language format")
    return orig + extra[2:]


def write_zip(path, src, additions):
    new = dict(validate_files(path.name, additions))
    shared = set(src.namelist()) & set(new)
    ensure(
        shared == (STRINGS if path.name == PAKS[0] else set()),
        "Unexpected overlap with original content",
    )
    with ZipFile(path, "x", ZIP_DEFLATED, compresslevel=3) as out:
        for key in src.namelist():
            value = src.read(key)
            if key in shared:
                value = append_words(value, new.pop(key))
            out.writestr(ZipInfo(key), value, compress_type=ZIP_DEFLATED, compresslevel=3)
        for key, value in new.items():
            out.writestr(ZipInfo(key), value, compress_type=ZIP_DEFLATED, compresslevel=3)


def check_archive(name, original, result, manifest=ADDED):
    with ZipFile(original) as src, ZipFile(result) as dst:
        source_names = set(src.namelist())
        expected = source_names | set(manifest[name])
        ensure(
            len(dst.namelist()) == len(expected) and set(dst.namelist()) == expected,
            "Unexpected file list",
        )
        for n in src.namelist():
            old = src.read(n)
            value = dst.read(n)
            ensure(
                (value.startswith(old) if n in STRINGS else value == old),
                f"Original entry changed: {n}",
            )

        def additions():
            for n in manifest[name]:
                value = dst.read(n)
                if n in STRINGS:
                    value = b"\xff\xfe" + value[len(src.read(n)) :]
                yield n, value

        count = sum(1 for _ in validate_files(name, additions(), manifest))
        print(f"  {name}: {len(source_names)} original, {count} Travo entries verified.")


def build(root, dest):
    if not __debug__:
        raise RuntimeError("Run without Python optimization (-O).")
    check_base(root)
    ensure(not any((dest / n).exists() for n in PAKS), "The output folder must be empty.")
    import calibrate

    for name, generate in zip(PAKS, (calibrate.conversion, calibrate.colours)):
        print(f"Building {name} ...", flush=True)
        with ZipFile(root / name) as original:
            write_zip(dest / name, original, generate(original))
        check_archive(name, root / name, dest / name)
    check_base(root)
    return fingerprints(dest)
