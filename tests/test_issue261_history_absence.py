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


@pytest.mark.parametrize("state", ["baseline", "empty", "file", "inaccessible"])
def test_refuse_unverified_absence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str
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
            require_history_absent=True,
        )
    assert _snapshot(tmp_path) == before
    with pytest.raises(StudentRosterEditConflictError) as error:
        commit_student_roster_edit(
            tmp_path, CLASS, change, confirmed=True,
            expected_current_state_token=edit.current_state_token,
            expected_candidate_state_token=edit.candidate_state_token,
            require_history_absent=True,
        )
    assert error.value.reason == "history_conflict"
    assert _snapshot(tmp_path) == before
