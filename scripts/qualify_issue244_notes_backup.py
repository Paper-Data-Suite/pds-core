"""Qualify opaque Notes custody using the exact released Suite composition."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pds_core.notes_service import create_note, edit_note  # noqa: E402
from pds_core.notes_records import encode_note  # noqa: E402
from pds_core.notes_storage import (  # noqa: E402
    NotesConflictError,
    get_note,
    list_notes,
    notes_dir,
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _inventory(root: Path) -> dict[str, dict[str, object]]:
    return {
        path.relative_to(root).as_posix(): {"size": path.stat().st_size, "sha256": _sha(path)}
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _run(suite_python: Path, args: list[str], *, workspace: Path, cwd: Path) -> str:
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment["PDS_WORKSPACE_ROOT"] = str(workspace)
    result = subprocess.run(
        [str(suite_python), "-I", "-m", "paper_data_suite", *args],
        cwd=cwd,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            f"Suite {' '.join(args)} returned {result.returncode}: "
            f"{(result.stderr or result.stdout)[-1200:]}"
        )
    return result.stdout


def _assert_conflict(workspace: Path, note_id: str) -> None:
    for operation in (
        lambda: list_notes(workspace),
        lambda: get_note(note_id, workspace),
        lambda: edit_note(note_id, "Refused synthetic edit", expected_revision=1, workspace_root=workspace),
    ):
        try:
            operation()
        except NotesConflictError:
            continue
        raise AssertionError("Unresolved Notes conflict was not refused")


def qualify(suite_python: Path, work_root: Path) -> dict[str, Any]:
    if work_root.exists():
        raise ValueError("work root must not already exist")
    work_root.mkdir(parents=True)
    source = work_root / "source-workspace"
    source.mkdir()
    backup_parent = work_root / "backups"
    backup_parent.mkdir()
    restored = work_root / "restored-workspace"

    note = create_note("task", "Synthetic Core 244 backup task", workspace_root=source)
    original = notes_dir(source) / f"{note.note_id}.json"
    conflict = original.with_name(f"{original.stem} (Laptop conflicted copy).json")
    conflict.write_bytes(
        encode_note(replace(note, text="Divergent synthetic conflict copy")).encode("utf-8")
    )
    (source / "sentinel.txt").write_text("synthetic sentinel 244\n", encoding="utf-8")
    before = _inventory(source)
    _assert_conflict(source, note.note_id)

    create_output = _run(
        suite_python, ["backup", "create", "--destination", str(backup_parent), "--yes"],
        workspace=source, cwd=work_root,
    )
    backups = list(backup_parent.iterdir())
    if len(backups) != 1 or not backups[0].is_dir():
        raise AssertionError("Suite did not publish exactly one backup")
    backup = backups[0]
    verify_output = _run(
        suite_python, ["backup", "verify", str(backup)], workspace=source, cwd=work_root,
    )
    manifest = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
    manifest_files = {
        entry["path"]: {"size": entry["size"], "sha256": entry["sha256"]}
        for entry in manifest["files"]
    }
    if manifest_files != before or _inventory(backup / "workspace") != before:
        raise AssertionError("Suite backup payload or manifest differs from source")

    restore_output = _run(
        suite_python,
        ["backup", "restore", str(backup), "--destination", str(restored), "--yes"],
        workspace=source, cwd=work_root,
    )
    if _inventory(restored) != before or _inventory(source) != before:
        raise AssertionError("Restored or source bytes differ from pre-backup source")
    _assert_conflict(restored, note.note_id)

    return {
        "source_core_version": __import__("pds_core").__version__,
        "suite_python": str(suite_python),
        "source": str(source),
        "backup": str(backup),
        "restored": str(restored),
        "note_id": note.note_id,
        "notes_files": {
            path: details for path, details in before.items() if path.startswith(".pds/notes/v1/")
        },
        "manifest_files_match": True,
        "backup_payload_match": True,
        "restored_match": True,
        "source_unchanged": True,
        "restored_conflict_refused": True,
        "suite_outputs": {
            "create": create_output.strip(),
            "verify": verify_output.strip(),
            "restore": restore_output.strip(),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite-python", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    evidence = qualify(args.suite_python.resolve(), args.work_root.resolve())
    args.evidence.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Core #244 Suite Notes backup and restore: PASS ({args.evidence})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
