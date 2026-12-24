"""Independent review regressions for public destinations and year coordination."""
from __future__ import annotations

from datetime import datetime, timezone
from io import StringIO
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from pds_core import enrollment_history as history
from pds_core._enrollment_history import EnrollmentHistoryError, EnrollmentRecord
from pds_core._enrollment_history_storage import write_baseline_locked
from pds_core.class_metadata import (
    ClassMetadataWriteError, load_class_metadata_for_class, write_class_metadata,
)
from pds_core.classroom_admin_preview import SchoolYearChange
from pds_core.classroom_menu_readonly import run_classroom_student_edit_preview
from pds_core.classroom_school_year_commit import (
    SchoolYearConflictError, commit_guarded_school_year_change, plan_guarded_school_year_change,
)
from pds_core.local_open import _create_windows_junction, _remove_viewer_junction
from pds_core.rosters import RosterWriteError, write_roster
from pds_core.school_years import get_active_school_year, school_year_state_path
from pds_core.teacher_context import SharedTeacherMenuRequest, TeacherContextHint, TeacherDurability
from tests.test_issue261_reviewed import snapshot
from tests.witness_issue261_exact import CLASS, YEAR, prepare, roster


@pytest.mark.parametrize("metadata", [False, True])
@pytest.mark.parametrize("target", [
    "final", "pending", "abandoned", "missing", "alias", "alias-missing", "absent",
])
def test_reserved_destination(tmp_path: Path, target: str, metadata: bool) -> None:
    root = tmp_path / "workspace"
    root.mkdir()
    folder = prepare(root, target != "absent").parent
    ledger = folder / "enrollment_history"
    path = ledger / "new.json"
    if target in ("final", "alias"):
        path = next(ledger.glob("00000-*.json"))
    if target.startswith("alias"):
        link = tmp_path / "alias"
        if os.name == "nt":
            _create_windows_junction(link, ledger)
        else:
            link.symlink_to(ledger, target_is_directory=True)
        path = link / path.name
    elif target == "pending":
        path = ledger / "pending.json"
    elif target == "abandoned":
        path = ledger / ("abandoned-" + "a"*64 + ".json")
    elif target == "absent":
        path = ledger / "new" / "file.json"
    before = snapshot(root)
    state = history.query_enrollment_membership(root, CLASS, YEAR, "s1")
    meta = load_class_metadata_for_class(root, CLASS)
    try:
        # The public operation must not even create a transient writer lock.
        with patch.object(Path, "open", autospec=True, side_effect=Path.open) as opened:
            if metadata:
                with pytest.raises(ClassMetadataWriteError):
                    write_class_metadata(path, meta, overwrite=True)
            else:
                with pytest.raises(RosterWriteError):
                    write_roster(path, roster("s1"), overwrite=True)
            assert not any(c.args[0].name == ".roster.write.lock" for c in opened.call_args_list)
        assert snapshot(root) == before
        assert history.query_enrollment_membership(root, CLASS, YEAR, "s1") == state
        if target != "absent":
            assert state.history_integrity == "coherent"
    finally:
        if target.startswith("alias"):
            _remove_viewer_junction(link)


@pytest.mark.parametrize("entry", ["api", "menu"])
@pytest.mark.parametrize("winner", ["close", "baseline"])
def test_year_boundary(tmp_path: Path, entry: str, winner: str, monkeypatch: pytest.MonkeyPatch) -> None:
    path = prepare(tmp_path, False)
    year = school_year_state_path(tmp_path)
    year_bytes = year.read_bytes()
    change = SchoolYearChange("close")
    end = datetime(2027, 6, 30, tzinfo=timezone.utc)
    plan = plan_guarded_school_year_change(tmp_path, change, effective_at=end)
    attempts: list[str] = []

    def close() -> None:
        try:
            commit_guarded_school_year_change(
                tmp_path, change, effective_at=end, confirmed=True,
                expected_current_state_token=plan.current_state_token,
                expected_candidate_state_token=plan.candidate_state_token,
            )
        except SchoolYearConflictError:
            attempts.append("blocked")
        else:
            attempts.append("closed")

    def competing(root: str | Path, record: EnrollmentRecord) -> None:
        close()
        write_baseline_locked(root, record)

    monkeypatch.setattr(history, "write_baseline_locked", competing)
    if entry == "api":
        review = history.plan_enrollment_baseline(tmp_path, CLASS, YEAR)
        if winner == "close":
            close()
            with pytest.raises(EnrollmentHistoryError):
                history.commit_enrollment_baseline(review, confirmed=True, verified_local_admin=True)
        else:
            history.commit_enrollment_baseline(review, confirmed=True, verified_local_admin=True)
    else:
        answers = iter(["2", "1", "H", "LOCAL ONLY", "C"])
        def read() -> str:
            answer = next(answers, "Q")
            if answer == "C" and winner == "close":
                close()
            return answer
        receipt = run_classroom_student_edit_preview(
            SharedTeacherMenuRequest("PDS Core", "synthetic", TeacherContextHint(workspace_root=tmp_path)),
            read_line=read, output=StringIO(), error_output=StringIO(),
        )
        assert (receipt.durability == TeacherDurability.COMMITTED) == (winner == "baseline")
    assert not (tmp_path / ".school-year.write.lock").exists()
    assert not path.with_name(".roster.write.lock").exists()
    if winner == "close":
        assert attempts == ["closed"] and get_active_school_year(tmp_path) is None
        assert not path.with_name("enrollment_history").exists()
    else:
        assert attempts == ["blocked"] and year.read_bytes() == year_bytes
        assert get_active_school_year(tmp_path) == YEAR
        assert history.query_enrollment_membership(tmp_path, CLASS, YEAR, "s1").history_integrity == "coherent"
        close()
        assert attempts[-1] == "closed"


def test_shared_activation_denied(tmp_path: Path) -> None:
    prepare(tmp_path, False)
    before = snapshot(tmp_path)
    answers = iter(["2", "1", "H", "LOCAL ONLY", "C"])
    errors = StringIO()
    run_classroom_student_edit_preview(
        SharedTeacherMenuRequest("Quillan", "synthetic", TeacherContextHint(workspace_root=tmp_path)),
        read_line=lambda: next(answers, "Q"), output=StringIO(), error_output=errors,
    )
    assert "standalone Core" in errors.getvalue()
    assert snapshot(tmp_path) == before


def test_unconfirmed_never_locks(tmp_path: Path) -> None:
    prepare(tmp_path, False)
    review = history.plan_enrollment_baseline(tmp_path, CLASS, YEAR)
    with patch("pds_core.classroom_school_year_commit._local_year_lock") as year_lock:
        for confirmed, local in ((False, True), (True, False)):
            with pytest.raises(EnrollmentHistoryError):
                history.commit_enrollment_baseline(
                    review, confirmed=confirmed, verified_local_admin=local,
                )
        year_lock.assert_not_called()
