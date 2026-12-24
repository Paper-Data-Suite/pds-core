"""Materialize a review tree from three existing commits without changing any ref."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

BASE = "87a30fcc0bc3498778a9e4de8fb1535e168d096b"
AUDIT = "1ddacea2f6d0a632683c03abadbc1cb99108d35a"
REVIEW_TREE = "f1e8ffadfc4c8b8eda5f275e8f642dbf567c6e29"
WRITERS = "7ea142dac39a68dd1a27df42eae2520627981159"
EVIDENCE = "3b52cc73fdf031c1391d53256e92bea2f86a2327"
VERSION_FILES = {
    "pds_core/__init__.py", "pyproject.toml", "tests/test_release_metadata.py",
    "tests/test_v064_release_documentation.py", "tests/test_v065_release_documentation.py",
    "tests/test_v066_postrelease_documentation.py",
}
PARSER = "pds_core/cli_support/parser.py"


def git(*args: str, data: bytes | None = None, index: Path | None = None) -> bytes:
    env = dict(os.environ)
    if index is not None:
        env["GIT_INDEX_FILE"] = str(index)
    return subprocess.run(["git", *args], input=data, stdout=subprocess.PIPE,
                          check=True, env=env).stdout


def entries(ref: str) -> dict[str, bytes]:
    result = {}
    for line in git("ls-tree", "-rz", ref).split(b"\0"):
        if line:
            info, path = line.split(b"\t", 1)
            result[path.decode()] = info.replace(b" blob ", b" ")
    return result


def assemble(audit: str) -> str:
    base = entries(BASE)
    result = entries(audit)
    for ref in (WRITERS, EVIDENCE):
        files = entries(ref)
        if base.keys() - files.keys():
            raise ValueError("Unexpected deletion")
        for name, item in files.items():
            if base.get(name) == item:
                continue
            if result.get(name) != base.get(name) and result.get(name) != item:
                if name in VERSION_FILES and ref == WRITERS:
                    if git("show", WRITERS + ":" + name).replace(b"0.6.8.dev1", b"0.6.8") != git(
                        "show", audit + ":" + name
                    ):
                        raise ValueError("Unexpected version drift: " + name)
                    continue
                if name != PARSER or ref != EVIDENCE:
                    raise ValueError("Unreviewed overlap: " + name)
                source = git("show", WRITERS + ":" + name)
                original = b'"academic_result_set", "intervention_record_set"'
                combined = source.replace(original, original + b', "academic_evidence_set"')
                oid = git("hash-object", "-w", "--stdin", data=combined).strip()
                if oid != b"4f64f992a9d618b2fc77d2f4b00d9b7d8383179f":
                    raise ValueError("CLI reconciliation differs from reviewed parser")
                item = b"100644 " + oid
            result[name] = item
    with tempfile.TemporaryDirectory() as temp:
        index = Path(temp) / "index"
        rows = b"".join(info + b"\t" + path.encode() + b"\0" for path, info in result.items())
        git("update-index", "-z", "--index-info", data=rows, index=index)
        return git("write-tree", index=index).decode().strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if git("status", "--porcelain"):
        raise ValueError("Run from a clean audit checkout")
    audit = AUDIT
    tree = assemble(audit)
    if tree != REVIEW_TREE:
        raise ValueError("Source tree differs from the reviewed integration")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    archive = output / "source.zip"
    git("-c", "core.autocrlf=false", "archive", "--format=zip", "-o", str(archive), tree)
    with zipfile.ZipFile(archive) as source:
        source.extractall(output / "src")
    manifest = dict(base=BASE, writers=WRITERS, evidence=EVIDENCE, audit=audit, tree=tree,
                    epoch=int(git("show", "-s", "--format=%ct", audit)))
    (output / "source.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
