"""#261 failing-before source witness. Select this file explicitly in Lab.

Use a fresh admitted fictional source-test sandbox per case, with isolated
pytest temp, profile and caches. No existing fixture or workspace input.
The four baseline cases must fail on an unsafe commit. A missing injection
is a broken witness, never evidence of a fix. Retarget the hook if the
writer changes. This file does not confer installed runtime admission.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

import pds_core.roster_edits as edits
import pds_core.roster_imports as imports
from pds_core.classes import write_class_roster
from pds_core.enrollment_history import (
    commit_enrollment_baseline,
    plan_enrollment_baseline,
    query_enrollment_membership,
)
from pds_core.rosters import create_roster
from pds_core.routes import class_roster_path
from pds_core.school_years import open_school_year
from pds_core.class_metadata import create_class_metadata, write_class_metadata_for_class
from pds_core.teacher_context import TeacherDurability
from tests import test_issue241_roster_cli as student_cli
from tests.cli.test_cli_roster_imports import _run_json
from tests.test_issue242_roster_import_menu import (
    CLASS, START, YEAR, _csv, _go, _invoke, _row,
)


def _files(root: Path) -> dict[Path, bytes]:
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def _cli(root: Path, source: Path, capsys: pytest.CaptureFixture[str]) -> bool:
    common = ("--workspace", str(root), "roster")
    code, payload, err = _run_json(
        capsys, *common, "import-preview", CLASS, str(source), "--format", "json"
    )
    assert code == 0 and not err
    data = payload["data"]
    assert isinstance(data, dict)
    code, _, _ = _run_json(
        capsys, *common, "import-commit", CLASS, str(source),
        "--expected-current-state-token", str(data["current_state_token"]),
        "--expected-candidate-state-token", str(data["candidate_state_token"]),
        "--format", "json",
    )
    assert code in (0, 1)
    return code == 0


@pytest.mark.parametrize("operation", ["import", "remove"])
@pytest.mark.parametrize("route", ["cli", "menu"])
@pytest.mark.parametrize("intervene", [False, True], ids=["control", "baseline"])
def test_write_at_lock_boundary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], route: str, intervene: bool, operation: str,
) -> None:
    root = tmp_path / "workspace"
    root.mkdir()
    open_school_year(root, YEAR, opened_at=START)
    write_class_metadata_for_class(
        root, create_class_metadata(CLASS, YEAR, created_at=START)
    )
    original = [_row("1001"), _row("1002")]
    write_class_roster(root, create_roster(CLASS, original), overwrite=False)
    source = _csv(root, original[:1])
    candidate = source.read_bytes()
    target = class_roster_path(root, CLASS)
    relative = target.relative_to(root)
    before = _files(root)
    assert before[relative] != candidate
    assert query_enrollment_membership(
        root, CLASS, YEAR, "1002"
    ).history_integrity == "not_established"
    writer = imports if operation == "import" else edits
    real_lock = writer.acquire_roster_write_lock
    snapshots: list[dict[Path, bytes]] = []

    @contextmanager
    def boundary(path: Path, *, create_parent: bool = False) -> Iterator[None]:
        assert path == target and not snapshots
        # The classroom holds a transient, empty year lock until return.
        year_lock = Path(".school-year.write.lock")
        transient = {year_lock: b""} if route == "menu" else {}
        assert _files(root) == {**before, **transient}
        if intervene:
            # Enrollment uses its own import of the real lock. Complete and
            # release the independent write before the legacy writer enters.
            receipt = commit_enrollment_baseline(
                plan_enrollment_baseline(root, CLASS, YEAR), confirmed=True, verified_local_admin=True
            )
            assert receipt.outcome == "baseline_established"
            current = query_enrollment_membership(root, CLASS, YEAR, "1002")
            assert current.status == "current" and current.history_integrity == "coherent"
        snapshot = _files(root)
        if route == "menu":
            assert snapshot.pop(year_lock) == b""
        assert all(snapshot.get(p) == b for p, b in before.items())
        assert (snapshot != before) == intervene
        snapshots.append(snapshot)
        with real_lock(path, create_parent=create_parent):
            yield

    monkeypatch.setattr(writer, "acquire_roster_write_lock", boundary)
    if route == "cli" and operation == "remove":
        assert student_cli.CLASS == CLASS
        change = student_cli._source(tmp_path, student_cli._change("remove", "1002"))
        original_change = change.read_bytes()
        preview = student_cli._preview(root, change)
        status, payload, errors = student_cli._commit(root, change, preview)
        assert status in (0, 4) and not errors
        success = status == 0
        assert payload["ok"] is success and change.read_bytes() == original_change
    elif route == "cli":
        success = _cli(root, source, capsys)
    else:
        # Disable the test-only shortcut so normal capability dispatch runs.
        answers = _go(source, "C") if operation == "import" else ["2", "1", "2", "R", "C"]
        result, _, _ = _invoke(root, monkeypatch, answers, enabled=False)
        assert result.durability in (TeacherDurability.COMMITTED, TeacherDurability.NO_CHANGE)
        success = result.durability is TeacherDurability.COMMITTED

    assert len(snapshots) == 1, "Legacy lock boundary was not exercised"
    reviewed = snapshots[0]
    after = _files(root)
    dropped = query_enrollment_membership(root, CLASS, YEAR, "1002")
    retained = query_enrollment_membership(root, CLASS, YEAR, "1001")
    assert _files(root) == after and source.read_bytes() == candidate
    assert dropped.current_presence is (intervene and not success)
    assert retained.current_presence is True
    if success:
        assert after == {**reviewed, relative: candidate}
        if intervene:
            assert dropped.status == retained.status == "conflicted"
            assert dropped.history_integrity == retained.history_integrity == "conflicted"
            pytest.fail(f"{route} accepted stale {operation} over a new baseline, ledger unchanged")
        assert dropped.status == "unknown" and retained.status == "current"
        assert dropped.history_integrity == retained.history_integrity == "not_established"
    else:
        assert intervene, "Untracked control write failed"
        assert after == reviewed
        assert dropped.status == retained.status == "current"
        assert dropped.history_integrity == retained.history_integrity == "coherent"
