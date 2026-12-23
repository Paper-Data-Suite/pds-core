"""Source regressions for the optional roster-only writer precondition."""

from pathlib import Path

import pytest

from pds_core.roster_edits import (
    StudentRosterChange,
    StudentRosterEditConflictError,
    commit_student_roster_edit,
    plan_student_roster_edit,
)
from pds_core.roster_imports import (
    RosterImportHistoryConflictError,
    commit_roster_import,
    plan_roster_import,
)
from pds_core.routes import class_dir
from tests.test_issue256_enrollment_transactions import CLASS, establish, roster, setup_class


def _snapshot(root: Path) -> dict[Path, bytes | None]:
    return {
        path.relative_to(root): path.read_bytes() if path.is_file() else None
        for path in root.rglob("*")
    }


@pytest.mark.parametrize("guard", [{}, {"require_history_absent": False}, {"require_history_absent": True}])
@pytest.mark.parametrize("state", ["baseline", "empty", "file", "inaccessible"])
def test_refuse_unverified_absence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str, guard: dict[str, bool]
) -> None:
    setup_class(tmp_path)
    candidate = roster("s1")
    change = StudentRosterChange("remove", "s2", {})
    full = plan_roster_import(tmp_path, CLASS, candidate)
    edit = plan_student_roster_edit(tmp_path, CLASS, change)
    history = class_dir(tmp_path, CLASS) / "enrollment_history"
    if state == "baseline":
        establish(tmp_path)
    elif state == "empty":
        history.mkdir()
    elif state == "file":
        history.write_bytes(b"invalid synthetic entry")
    else:
        original = Path.lstat

        def denied(path: Path) -> object:
            if path == history:
                raise PermissionError("synthetic denial")
            return original(path)

        monkeypatch.setattr(Path, "lstat", denied)

    before = _snapshot(tmp_path)
    with pytest.raises(RosterImportHistoryConflictError):
        commit_roster_import(
            tmp_path, CLASS, candidate,
            expected_current_state_token=full.current_state_token,
            expected_candidate_state_token=full.candidate_state_token,
            **guard,
        )
    assert _snapshot(tmp_path) == before
    with pytest.raises(StudentRosterEditConflictError) as error:
        commit_student_roster_edit(
            tmp_path, CLASS, change, confirmed=True,
            expected_current_state_token=edit.current_state_token,
            expected_candidate_state_token=edit.candidate_state_token,
            **guard,
        )
    assert error.value.reason == "history_conflict"
    assert _snapshot(tmp_path) == before

@pytest.mark.parametrize("route", ["class", "path", "metadata", "missing"])
def test_legacy_destination(tmp_path: Path, route: str) -> None:
    from pds_core.classes import write_class_roster
    from pds_core.class_metadata import (
        ClassMetadataWriteError, load_class_metadata_for_class, write_class_metadata_for_class,
    )
    from pds_core.rosters import RosterWriteError, write_roster
    from dataclasses import replace

    setup_class(tmp_path)
    establish(tmp_path)
    path = class_dir(tmp_path, CLASS) / "roster.csv"
    if route == "missing":
        path.unlink()
    before = _snapshot(tmp_path)
    with pytest.raises((RosterWriteError, ClassMetadataWriteError)):
        if route == "metadata":
            meta = load_class_metadata_for_class(tmp_path, CLASS)
            write_class_metadata_for_class(tmp_path, replace(meta, school_year="2027-2028"), overwrite=True)
        elif route == "class":
            write_class_roster(tmp_path, roster("s1"), overwrite=True)
        else:
            write_roster(path, roster("s1"), overwrite=True)
    assert _snapshot(tmp_path) == before
    write_roster(path.with_name("export.csv"), roster("s1"))

def test_activation_requires_exclusive_admin(tmp_path: Path) -> None:
    from pds_core.enrollment_history import (
        commit_enrollment_baseline, plan_enrollment_baseline,
    )
    from pds_core._enrollment_history import EnrollmentHistoryError
    from tests.test_issue256_enrollment_transactions import YEAR
    setup_class(tmp_path)
    review = plan_enrollment_baseline(tmp_path, CLASS, YEAR)
    before = _snapshot(tmp_path)
    with pytest.raises(EnrollmentHistoryError):
        commit_enrollment_baseline(review, confirmed=True)
    assert _snapshot(tmp_path) == before
