"""Build a deterministic offline payload from an assembled source export."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.surface_v068 import REQUIRED, WHEEL, digest  # noqa: E402


def fetch(house: Path, pins: dict[str, str]) -> None:
    house.mkdir(parents=True, exist_ok=True)
    fixture = json.loads((ROOT / "tests/fixtures/released_consumers/v5/manifest.json").read_text())
    releases = {r["release"]["wheel"]: (r["repository"], r["release"]["tag"])
                for r in fixture["consumers"]}
    releases["pds_core-0.6.7-py3-none-any.whl"] = ("Paper-Data-Suite/pds-core", "v0.6.7")
    for name, expected in pins.items():
        target = house / name
        if not target.exists():
            if name in releases:
                repo, tag = releases[name]
                subprocess.run(["gh", "release", "download", tag, "-R", repo,
                                "-p", name, "-D", str(house)], check=True)
            else:
                project, version = name.split("-")[:2]
                with urllib.request.urlopen(
                    f"https://pypi.org/pypi/{project}/{version}/json", timeout=30
                ) as response:
                    matches = [r["url"] for r in json.load(response)["urls"]
                               if r["filename"] == name and r["digests"]["sha256"] == expected]
                if len(matches) != 1 or not matches[0].startswith("https://files.pythonhosted.org/"):
                    raise ValueError(name)
                with urllib.request.urlopen(matches[0], timeout=120) as download:
                    data = download.read()
                if hashlib.sha256(data).hexdigest() != expected:
                    raise ValueError(name)
                with target.open("xb") as stream:
                    stream.write(data)
        if digest(target) != expected:
            raise ValueError("Dependency mismatch: " + name)


def verify_runtime(root: Path, wheel: Path, sdist: Path) -> int:
    expected = {p.relative_to(root).as_posix(): p.read_bytes()
                for p in (root / "pds_core").rglob("*")
                if p.is_file() and "__pycache__" not in p.parts}
    with zipfile.ZipFile(wheel) as archive:
        installed = {n: archive.read(n) for n in archive.namelist() if n.startswith("pds_core/")}
    with tarfile.open(sdist) as source:
        packaged = {}
        for member in source:
            if member.isfile() and member.name.startswith("pds_core-0.6.8/pds_core/"):
                stream = source.extractfile(member)
                if stream is None:
                    raise ValueError(member.name)
                packaged[member.name.split("/", 1)[1]] = stream.read()
    for observed in (installed, packaged):
        if observed != expected:
            differences = sorted(n for n in expected.keys() | observed.keys()
                                 if expected.get(n) != observed.get(n))
            raise ValueError(f"Source/package mismatch: {differences}")
    return len(expected)


def build(house: Path, out: Path, platform: str, acquire: bool) -> None:
    base = ROOT.parent
    release = json.loads((base / "source.json").read_text(encoding="utf8"))
    wheel = base / "dist" / WHEEL
    sdist = base / "dist/pds_core-0.6.8.tar.gz"
    release.update(sha256=digest(wheel), sdist=digest(sdist), platform=platform,
                   runtime_files=verify_runtime(ROOT, wheel, sdist))
    pins = json.loads((ROOT / "scripts/v068_wheels.json").read_text())[platform]
    if acquire:
        fetch(house, pins)
    files = {n: (ROOT / n).read_bytes() for n in REQUIRED
             if n != WHEEL and not n.startswith("wheels/")}
    files[WHEEL] = wheel.read_bytes()
    files["release.json"] = json.dumps(release, sort_keys=True).encode()
    for name, expected in pins.items():
        data = (house / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Dependency mismatch: " + name)
        files["wheels/" + name] = data
    if set(REQUIRED) - files.keys():
        raise ValueError("Incomplete payload")
    files["inventory.json"] = json.dumps(
        {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}, sort_keys=True
    ).encode()
    files["__main__.py"] = (ROOT / "scripts/surface_v068.py").read_bytes()
    if platform == "amd64":
        files["__main__.py"] = files["__main__.py"].replace(
            b'TARGET = "arm64"', b'TARGET = "amd64"', 1,
        )
    with zipfile.ZipFile(out, "x") as bundle:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name)
            entry.create_system = 0
            bundle.writestr(entry, data)
    with zipfile.ZipFile(out) as bundle:
        if set(bundle.namelist()) != files.keys() or any(bundle.read(k) != v for k, v in files.items()):
            raise ValueError("Archive readback mismatch")
    print(json.dumps(release), digest(out))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("wheelhouse", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--platform", choices=["amd64", "arm64"], default="arm64")
    args = parser.parse_args()
    build(args.wheelhouse, args.output, args.platform, args.fetch)
