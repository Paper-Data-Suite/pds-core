"""Owner-run #263 installed Quillan Home 3 matrix, explicit synthetic lab only.

Invoke through the standalone test interpreter (not the source checkout)
after authenticating both wheels. No external requests, production
workspace discovery, installation, or configuration outside the lab.
See docs/issue263_candidate_evidence.md for observed Linux evidence and
remaining Windows acceptance. The test runner supplies --basetemp under
the verified lab and an isolated profile before this module imports PDS.
"""

from __future__ import annotations

from datetime import datetime, timezone
from importlib import import_module
from importlib.metadata import version
from io import StringIO
import json
import os
from pathlib import Path
from shutil import copytree
import stat
import sys
from typing import Any

import pytest


def _ordinary(path: Path) -> None:
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    ):
        raise RuntimeError("Redirected qualification path; refused.")


def _contained(root: Path, path: Path, *, exists: bool = True) -> Path:
    if not path.is_absolute() or path.resolve(strict=False) != path:
        raise RuntimeError("Qualification path must be absolute and canonical.")
    if not path.is_relative_to(root):
        raise RuntimeError("Qualification path outside explicit synthetic lab.")
    for part in reversed((path, *path.parents)):
        try:
            _ordinary(part)
        except FileNotFoundError:
            if part == path and exists:
                raise RuntimeError('Required qualification path missing.') from None
    if exists and not path.exists():
        raise RuntimeError("Required qualification path missing.")
    return path


def _lab_guard() -> Path:
    raw = os.environ.get("PDS_ISSUE263_LAB_ROOT")
    if not raw:
        raise RuntimeError("Set the explicit Issue #263 synthetic lab root.")
    root = Path(raw)
    _contained(root, root)
    marker = _contained(root, root / ".pds-synthetic-marker.json")
    expected = {
        "schema": 1, "identity": "pds-core-263-synthetic-v1",
        "purpose": "disposable fictional development only",
    }
    # Marker is created explicitly on a fresh owned lab only, never on an
    # arbitrary pre-existing folder. Absence or mismatch is a hard refusal.
    if json.loads(marker.read_text(encoding="utf-8")) != expected:
        raise RuntimeError("Foreign or invalid Issue #263 lab marker.")
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
                "XDG_CONFIG_HOME", "TEMP", "TMP", "TMPDIR"):
        raw_path = os.environ.get(key)
        if not raw_path:
            raise RuntimeError("Missing isolated synthetic profile variable.")
        _contained(root, Path(raw_path), exists=False)
    configured = os.environ.get("PDS_WORKSPACE_ROOT")
    if not configured:
        raise RuntimeError("Require explicit synthetic workspace canary before tests.")
    selected = _contained(root, Path(configured))
    if selected != root / "workspaces" / "default":
        raise RuntimeError("Unexpected initial workspace canary.")
    expected_canary = {
        "schema": 1, "identity": expected["identity"], "role": "default-canary",
        "fictional": True,
    }
    canary_marker = _contained(root, selected / ".pds-synthetic-marker.json")
    if json.loads(canary_marker.read_text(encoding="utf-8")) != expected_canary:
        raise RuntimeError("Workspace canary marker mismatch.")
    return root


LAB = _lab_guard()
if sys.prefix == sys.base_prefix or not Path(sys.prefix).resolve().is_relative_to(LAB):
    raise RuntimeError('Use a separate installed test venv under the marked lab.')

# Imports only after the explicit root/profile guard. E402 is intentional.
from pds_core import teacher_menus  # noqa: E402
from pds_core.class_metadata import create_class_metadata, write_class_metadata_for_class  # noqa: E402
from pds_core.classes import write_class_roster  # noqa: E402
from pds_core.rosters import create_roster, write_roster  # noqa: E402
from pds_core.school_years import close_school_year, open_school_year  # noqa: E402
from pds_core.teacher_context import SharedTeacherMenuResult, TeacherDurability, TeacherMenuExit  # noqa: E402
from pds_core.workspace import get_workspace_config_path, resolve_workspace_root, save_workspace_root  # noqa: E402
import pds_core  # noqa: E402
quillan: Any = import_module('quillan')
menu: Any = import_module('quillan.menu')
MenuSessionContext: Any = import_module('quillan.menu_context').MenuSessionContext

for package, expected_version, module in (
    ("pds-core", "0.6.9", pds_core),
    ("quillan", "0.11.0", quillan),
):
    if version(package) != expected_version or module.__file__ is None:
        raise RuntimeError("Unexpected installed composition.")
    origin = Path(module.__file__).resolve()
    if not origin.is_relative_to(Path(sys.prefix).resolve()):
        raise RuntimeError("Source shadowing or unexpected import origin.")


def _snapshot(root: Path) -> dict[Path, bytes | None]:
    return {p.relative_to(root): p.read_bytes() if p.is_file() else None
            for p in root.rglob("*")}


@pytest.mark.parametrize("action", [
    "create", "first_import", "first_add", "replace", "add", "edit", "remove",
])
@pytest.mark.parametrize("change", ["saved", "environment", "year", "invalid", "unchanged", "cancel"])
def test_real_quillan_home_confirmation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
    action: str, change: str,
) -> None:
    _contained(LAB, tmp_path)
    if not tmp_path.is_relative_to(LAB / "tmp"):
        raise RuntimeError("Use the guarded lab tmp directory for all workspaces.")
    profile = tmp_path / "profile"
    profile.mkdir()
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(key, str(profile))
    # Deliberately remove the initial synthetic override ONLY after a separate
    # profile is established; the selection-sensitive path is the subject.
    monkeypatch.delenv("PDS_WORKSPACE_ROOT", raising=False)
    assert get_workspace_config_path().is_relative_to(profile)
    root = tmp_path / "a"
    root.mkdir()
    (root / ".synthetic-only").write_text("fictional Issue 263 A", encoding="ascii")
    year, key = "2030-2031", "fictional"
    start = datetime(2030, 9, 1, tzinfo=timezone.utc)
    open_school_year(root, year, opened_at=start)
    if action != "create":
        write_class_metadata_for_class(root, create_class_metadata(key, year, created_at=start))
    rows = [{"student_id": i, "first_name": "Fiction", "last_name": n, "period": "1"}
            for i, n in [("f001", "One"), ("f002", "Two"), ("f003", "Three")]]
    if action not in {"create", "first_add", "first_import"}:
        write_class_roster(root, create_roster(key, rows))
    csv = tmp_path / "fictional.csv"
    write_roster(csv, create_roster(key, rows[::-1]))
    csv_before = csv.read_bytes()
    other = copytree(root, tmp_path / "b")
    (other / ".synthetic-only").write_text("fictional Issue 263 B", encoding="ascii")
    _contained(LAB, root)
    _contained(LAB, other)
    save_workspace_root(root)
    assert resolve_workspace_root() == root
    other_before = _snapshot(other)
    add = ["A", "f004", "Fiction", "Four", "1", "DONE"]
    steps = (
        ["6", key, start.isoformat()] if action == "create" else
        ["2", "1", *{
            "first_import": ["I", str(csv), "N"],
            "replace": ["I", str(csv)],
            "first_add": add, "add": add,
            "edit": ["1", "E", "period", "5", "DONE"],
            "remove": ["1", "R"],
        }[action]]
    )
    last = "B" if change == "cancel" else "C"
    before: list[dict[Path, bytes | None]] = []

    class ConfirmationStream:
        def __init__(self, content: str) -> None:
            self.stream = StringIO(content)

        def readline(self, size: int = -1) -> str:
            answer = self.stream.readline(size)
            if answer.strip() == last and not before:
                if change in {"saved", "cancel"}:
                    save_workspace_root(other)
                elif change == "environment":
                    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(other))
                elif change == "year":
                    close_school_year(root, closed_at=datetime(2031, 6, 1, tzinfo=timezone.utc))
                elif change == "invalid":
                    get_workspace_config_path().write_bytes(b"{")
                before.append(_snapshot(root))
            return answer

    # Drive actual released Home option 3 with a synthetic terminal. The
    # receipt wrapper observes the real Core return; it replaces no behavior.
    receipts: list[SharedTeacherMenuResult] = []
    original = teacher_menus.run_workspace_classroom_menu

    def record(*args: Any, **kwargs: Any) -> SharedTeacherMenuResult:
        result = original(*args, **kwargs)
        receipts.append(result)
        return result

    monkeypatch.setattr(teacher_menus, "run_workspace_classroom_menu", record)
    home_choices = iter(["3", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(home_choices))
    monkeypatch.setattr(sys, "stdin", ConfirmationStream("\n".join([*steps, last, "Q"]) + "\n"))
    monkeypatch.setattr(menu, "_interactive_terminal", lambda: True)
    monkeypatch.setattr(menu, "clear_screen", lambda: None)
    ctx = MenuSessionContext(workspace_root=root)
    assert menu.launch_menu(lambda: 0, lambda _path: 0, lambda: 0, lambda: 0, ctx) == 0
    output = capsys.readouterr()
    assert len(before) == 1 and len(receipts) == 1, output.out[-300:] + output.err[-300:]
    receipt = receipts[0]
    assert _snapshot(other) == other_before and csv.read_bytes() == csv_before
    if change == "unchanged":
        assert receipt.durability is TeacherDurability.COMMITTED, output.err
        assert _snapshot(root) != before[0]
        assert "Classroom changes saved." in output.out
    else:
        assert receipt.durability is TeacherDurability.NO_CHANGE
        assert not receipt.change_scopes
        assert _snapshot(root) == before[0]
        if change != "cancel":
            assert receipt.exit is TeacherMenuExit.FAILED
            assert "Save refused" in output.out + output.err
        assert "No classroom changes reported." in output.out
        if change in {"saved", "environment", "cancel"}:
            assert ctx.workspace_root == other
            assert ctx.class_id is None and ctx.assignment_id is None


if __name__ == "__main__":
    # The owner-run entry point never accepts an arbitrary --basetemp argument.
    # Pytest may clean a reused basetemp before fixture checks run. Choose new
    # explicitly lab-contained paths, and make config/plugin discovery local.
    from uuid import uuid4

    if len(sys.argv) != 1:
        raise SystemExit("No arguments accepted; run the guarded script directly.")
    source = Path(__file__).resolve()
    _contained(LAB, source)
    parent = _contained(LAB, LAB / "tmp")
    run = parent / ("issue263-installed-" + uuid4().hex)
    _contained(LAB, run, exists=False)
    run.mkdir(exist_ok=False)
    pytest_config = run / "pytest.ini"
    with pytest_config.open("x", encoding="utf-8") as stream:
        stream.write("[pytest]\n")
    os.environ.pop("PYTEST_ADDOPTS", None)
    os.environ.pop("PYTEST_PLUGINS", None)
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    raise SystemExit(pytest.main([
        str(source), "-c", str(pytest_config), "-q",
        "--basetemp", str(run / "cases"),
        "-o", f"cache_dir={run / 'cache'}",
        f"--junitxml={run / 'results.xml'}",
    ]))
