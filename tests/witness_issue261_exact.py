"""Lab-only characterization of the original #256 canonical token boundary."""
from datetime import datetime, timezone
from pathlib import Path

from pds_core.class_metadata import create_class_metadata, write_class_metadata_for_class
from pds_core.classes import write_class_roster
from pds_core.enrollment_history import (
    commit_enrollment_baseline,
    commit_enrollment_import,
    plan_enrollment_baseline,
    plan_enrollment_import,
)
from pds_core._enrollment_history import EnrollmentHistoryError
from pds_core.rosters import Roster, create_roster
from pds_core.school_years import open_school_year

CLASS = "synthetic"
YEAR = "2026-2027"
WHEN = datetime(2026, 9, 1, tzinfo=timezone.utc)


def roster(*ids: str) -> Roster:
    return create_roster(CLASS, [
        {"student_id": sid, "first_name": "Test", "last_name": "Student", "period": "1"}
        for sid in ids
    ])


def prepare(root: Path, tracked: bool) -> Path:
    open_school_year(root, YEAR, opened_at=WHEN)
    metadata = create_class_metadata(CLASS, YEAR, created_at=WHEN)
    write_class_metadata_for_class(root, metadata, overwrite=False)
    write_class_roster(root, roster("s1", "s2"), overwrite=False)
    if tracked:
        commit_enrollment_baseline(plan_enrollment_baseline(root, CLASS, YEAR), confirmed=True, verified_local_admin=True)
    return root / "classes" / CLASS / "roster.csv"


def change_bytes(path: Path) -> None:
    raw = path.read_bytes()
    assert b"\r\n" in raw
    path.write_bytes(raw.replace(b"\r\n", b"\n"))


def test_exact_bytes_required(tmp_path: Path) -> None:
    path = prepare(tmp_path, True)
    candidate = roster("s1")
    review = plan_enrollment_import(tmp_path, CLASS, YEAR, candidate)
    change_bytes(path)
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert plan_enrollment_import(tmp_path, CLASS, YEAR, candidate).baseline.current == review.baseline.current
    try:
        commit_enrollment_import(review, candidate, confirmed=True)
    except EnrollmentHistoryError:
        pass
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
