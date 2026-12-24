"""Freeze release files without inheriting extraction times from the build host."""
from __future__ import annotations

import gzip
import json
from pathlib import Path
import shutil
import sys
import tarfile

WHEEL = "pds_core-0.6.8-py3-none-any.whl"
SDIST = "pds_core-0.6.8.tar.gz"


def freeze(folder: Path) -> None:
    """Read raw build output, preserve every file byte and emit reproducible archives."""
    epoch = json.loads((folder / "source.json").read_text(encoding="utf8"))["epoch"]
    raw, dist = folder / "raw", folder / "dist"
    dist.mkdir(exist_ok=False)
    shutil.copyfile(raw / WHEEL, dist / WHEEL)
    with (
        tarfile.open(raw / SDIST, "r:gz") as source,
        (dist / SDIST).open("xb") as output,
        gzip.GzipFile(filename="", mode="wb", fileobj=output, mtime=epoch) as compressed,
        tarfile.open(mode="w", fileobj=compressed, format=tarfile.PAX_FORMAT) as target,
    ):
        members = sorted(source.getmembers(), key=lambda m: m.name)
        if not members or len({m.name for m in members}) != len(members):
            raise ValueError("Empty or duplicate sdist inventory")
        for member in members:
            if not (member.isfile() or member.isdir()):
                raise ValueError("Unexpected sdist member type")
            item = member.replace(mtime=epoch, uid=0, gid=0, uname="", gname="")
            item.pax_headers = {k: v for k, v in member.pax_headers.items()
                                if k not in ("mtime", "atime", "ctime")}
            target.addfile(item, source.extractfile(member) if member.isfile() else None)

    with tarfile.open(raw / SDIST) as original, tarfile.open(dist / SDIST) as frozen:
        if sorted(original.getnames()) != frozen.getnames():
            raise ValueError("Changed sdist inventory")
        for entry in original:
            if entry.isfile():
                before = original.extractfile(entry)
                after = frozen.extractfile(entry.name)
                if before is None or after is None or before.read() != after.read():
                    raise ValueError("Changed sdist file: " + entry.name)


if __name__ == "__main__":
    freeze(Path(sys.argv[1]))
