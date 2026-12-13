"""End-to-end exact membership and teacher entry regression for #256."""
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

from pds_core._enrollment_history_storage import read_history
from pds_core._roster_write_lock import acquire_roster_write_lock
from pds_core.classroom_menu_readonly import run_classroom_student_edit_preview
from pds_core.classes import write_class_roster
from pds_core.enrollment_history import (
    EnrollmentMembership, commit_enrollment_import, commit_enrollment_rebaseline,
    plan_enrollment_import, plan_enrollment_recovery, query_enrollment_membership,
)
from pds_core.routes import class_roster_path
from pds_core.school_years import open_school_year
from pds_core.teacher_context import (
    SharedTeacherMenuRequest, SharedTeacherMenuResult, TeacherContextHint,
    TeacherDurability, TeacherMenuExit,
)
from tests.test_issue256_enrollment_transactions import CLASS, YEAR, establish, roster, setup_class


def test_query_current_historical_unknown_and_gap(tmp_path: Path) -> None:
    setup_class(tmp_path)
    def query(student: str) -> EnrollmentMembership:
        return query_enrollment_membership(tmp_path, CLASS, YEAR, student)
    assert query("s2").status == "current"
    assert query("s2").history_integrity == "not_established"
    assert query("missing").status == "unknown"
    assert not (tmp_path / "classes" / CLASS / "enrollment_history").exists()
    establish(tmp_path)
    candidate = roster("s1")
    receipt = commit_enrollment_import(plan_enrollment_import(tmp_path, CLASS, YEAR, candidate),
                                       candidate, confirmed=True)
    historical = query("s2")
    assert historical.status == "historically_verified"
    assert historical.current_presence is False
    assert historical.observed_at is not None and historical.evidence_digest is not None
    assert historical.history_head == receipt.history_head
    assert query("missing").status == "unknown"
    write_class_roster(tmp_path, roster("s1", "s3"), overwrite=True)
    conflict = query("s3")
    assert conflict.status == "conflicted" and conflict.current_presence is True
    assert query("s2").status == "conflicted"
    commit_enrollment_rebaseline(plan_enrollment_recovery(tmp_path, CLASS, YEAR), confirmed=True)
    assert query("s2").status == "historically_verified"
    assert query("s2").coverage_gaps == 1
    assert query("s3").status == "current"


def test_wrong_year_and_lock_never_certify(tmp_path: Path) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    wrong = query_enrollment_membership(tmp_path, CLASS, "2027-2028", "s1")
    assert wrong.status == "unknown" and wrong.current_presence is None
    with acquire_roster_write_lock(class_roster_path(tmp_path, CLASS)):
        locked = query_enrollment_membership(tmp_path, CLASS, YEAR, "s1")
        assert locked.status == "conflicted" and locked.current_presence is True


def test_classroom_baseline_then_remove(tmp_path: Path) -> None:
    setup_class(tmp_path)
    open_school_year(tmp_path, YEAR, opened_at=datetime(2026, 9, 1, tzinfo=timezone.utc))
    request = SharedTeacherMenuRequest(
        caller_application="PDS Core", return_token="synthetic",
        context=TeacherContextHint(workspace_root=tmp_path),
    )
    def run(answers: list[str]) -> tuple[SharedTeacherMenuResult, str, str]:
        choices = iter(answers)
        out, err = StringIO(), StringIO()
        receipt = run_classroom_student_edit_preview(
            request, read_line=lambda: next(choices), output=out, error_output=err,
        )
        return receipt, out.getvalue(), err.getvalue()
    receipt, _, _ = run(["2", "1", "H", "B", "B", "B", "B"])
    assert receipt.durability == TeacherDurability.NO_CHANGE
    assert not (tmp_path / "classes" / CLASS / "enrollment_history").exists()
    receipt, out, err = run(["2", "1", "H", "C"])
    assert receipt.exit == TeacherMenuExit.BACK
    assert receipt.durability == TeacherDurability.COMMITTED and not err
    assert "Observation starts now" in out
    receipt, out, err = run(["2", "1", "2", "R", "C"])
    assert receipt.durability == TeacherDurability.COMMITTED and not err
    assert "Verified enrollment history will be updated" in out
    query = query_enrollment_membership(tmp_path, CLASS, YEAR, "s2")
    assert query.status == "historically_verified"
    assert query.scope is not None
    assert len(read_history(tmp_path, query.scope).records) == 2
