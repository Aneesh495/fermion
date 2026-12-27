"""Build a deterministic, relocatable native scalar source kit."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_STORED

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "LICENSE",
    "docs/native-scalar.md",
    "requirements-native-scalar.txt",
    "src/Core/Math.qs",
    "tests/native_scalar/ScalarTests.qs",
    "tools/package_native_scalar.py",
    "tools/native_scalar.py",
    "tools/verify_qsharp_scalar.py",
    "tools/test_native_scalar_cli.py",
)
MANIFEST = "native-scalar-manifest.json"


def digest(data):
    return sha256(data).hexdigest()


def members(root):
    return {name: (root / name).read_bytes() for name in FILES}


def descriptor(contents):
    return (json.dumps({name: digest(contents[name]) for name in FILES},
                       sort_keys=True, indent=2) + "\n").encode()


def write_archive(path, contents):
    with ZipFile(path, "w", compression=ZIP_STORED) as output:
        for name, data in sorted(contents.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            output.writestr(info, data)


def build(root, output):
    contents = members(root)
    write_archive(output, {**contents, MANIFEST: descriptor(contents)})


def read_exact(path, expected):
    # Only read the known members of this locally generated package and
    # compare against the exact source checkout before running anything.
    with ZipFile(path) as archive:
        names = archive.namelist()
        if sorted(names) != sorted((*FILES, MANIFEST)):
            raise ValueError("unexpected package members")
        for name, original in expected.items():
            if archive.getinfo(name).file_size != len(original):
                raise ValueError("unexpected size: " + name)
        expected_manifest = descriptor(expected)
        if archive.getinfo(MANIFEST).file_size != len(expected_manifest):
            raise ValueError("unexpected manifest size")
        contents = {name: archive.read(name) for name in FILES}
        if contents != expected or archive.read(MANIFEST) != expected_manifest:
            raise ValueError("package content or manifest differs from source")
    return contents


def test(root, archive_only):
    expected = members(root)
    with tempfile.TemporaryDirectory(prefix="fermion-scalar-kit-") as tmp:
        work = Path(tmp)
        a, b = work / "first.zip", work / "second.zip"
        build(root, a)
        build(root, b)
        assert a.read_bytes() == b.read_bytes()
        contents = read_exact(a, expected)
        altered = work / "altered.zip"
        missing = work / "missing.zip"
        tampered = {**contents, MANIFEST: descriptor(contents)}
        name = "src/Core/Math.qs"
        changed = bytes([tampered[name][0] ^ 1]) + tampered[name][1:]
        write_archive(altered, {**tampered, name: changed})
        write_archive(missing, {k: v for k, v in tampered.items() if k != name})
        for bad in (altered, missing):
            try:
                read_exact(bad, expected)
            except ValueError:
                pass
            else:
                raise AssertionError("changed package accepted")
        relocated = work / "independent checkout"
        for name, data in contents.items():
            target = relocated / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        rebuild = work / "relocated.zip"
        build(relocated, rebuild)
        assert rebuild.read_bytes() == a.read_bytes()
        print("SCALAR KIT: deterministic byte-identical relocated rebuild; "
              "changed and missing member rejected; SHA256=" + digest(a.read_bytes()),
              flush=True)
        if not archive_only:
            subprocess.run([sys.executable, str(relocated / "tools/verify_qsharp_scalar.py")],
                           cwd=relocated, check=True)
            subprocess.run([sys.executable, str(relocated / "tools/test_native_scalar_cli.py")],
                           cwd=relocated, check=True)
            print("SCALAR KIT: exact relocated native replay passed", flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    pack = sub.add_parser("build")
    pack.add_argument("output", type=Path)
    check = sub.add_parser("test")
    check.add_argument("--archive-only", action="store_true",
                       help="verify source bytes and reproducibility, not native execution")
    args = parser.parse_args()
    if args.action == "build":
        build(ROOT, args.output)
        print(digest(args.output.read_bytes()))
    else:
        test(ROOT, args.archive_only)


if __name__ == "__main__":
    main()
