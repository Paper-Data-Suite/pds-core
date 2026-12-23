"""Opt-in history transaction integration with synthetic canonical rosters."""
from tests.external_drift import external_roster
from datetime import datetime, timezone
from pathlib import Path

import pytest

from pds_core._enrollment_history import EnrollmentHistoryError
from pds_core._enrollment_history_storage import read_history
from pds_core.class_metadata import create_class_metadata, write_class_metadata_for_class
from pds_core.classes import write_class_roster
from pds_core.enrollment_history import (
    EnrollmentCommitError,
    commit_enrollment_baseline,
    commit_enrollment_edit,
    commit_enrollment_import,
    plan_enrollment_baseline,
    plan_enrollment_edit,
    plan_enrollment_import,
    plan_enrollment_recovery,
    cleanup_enrollment_recovery,
)
from pds_core.roster_edits import StudentRosterChange
from pds_core.rosters import Roster, create_roster

CLASS = "synthetic"
YEAR = "2026-2027"


def roster(*ids: str) -> Roster:
    return create_roster(CLASS, [
        {"student_id": sid, "first_name": "Test", "last_name": "Student", "period": "1"}
        for sid in ids
    ])


def setup_class(root: Path, *, present: bool = True) -> None:
    from pds_core.school_years import open_school_year
    open_school_year(root, YEAR, opened_at=datetime(2026, 9, 1, tzinfo=timezone.utc))
    metadata = create_class_metadata(CLASS, YEAR, created_at=datetime(2026, 9, 1, tzinfo=timezone.utc))
    write_class_metadata_for_class(root, metadata, overwrite=False)
    if present:
        write_class_roster(root, roster("s1", "s2"), overwrite=False)


def establish(root: Path) -> None:
    commit_enrollment_baseline(plan_enrollment_baseline(root, CLASS, YEAR), confirmed=True, verified_local_admin=True)


def test_opt_in_drop_readd_and_noop(tmp_path: Path) -> None:
    setup_class(tmp_path)
    review = plan_enrollment_baseline(tmp_path, CLASS, YEAR)
    assert not (tmp_path / "classes" / CLASS / "enrollment_history").exists()
    with pytest.raises(EnrollmentHistoryError):
        commit_enrollment_baseline(review, confirmed=False)
    commit_enrollment_baseline(review, confirmed=True, verified_local_admin=True)
    change = StudentRosterChange("remove", "s2", {})
    result = commit_enrollment_edit(plan_enrollment_edit(tmp_path, CLASS, YEAR, change),
                                    change, confirmed=True)
    assert result.outcome == "committed"
    assert read_history(tmp_path, result.scope).records[-1].removals == ("s2",)
    candidate = roster("s1", "s2")
    result = commit_enrollment_import(plan_enrollment_import(tmp_path, CLASS, YEAR, candidate),
                                      candidate, confirmed=True)
    assert read_history(tmp_path, result.scope).records[-1].additions == ("s2",)
    same = commit_enrollment_import(plan_enrollment_import(tmp_path, CLASS, YEAR, candidate),
                                    candidate, confirmed=True)
    assert same.outcome == "no_change"
    assert same.history_head == result.history_head


def test_first_enrollment_and_checkpoint(tmp_path: Path) -> None:
    setup_class(tmp_path, present=False)
    establish(tmp_path)
    change = StudentRosterChange("add", "s1", {"first_name": "Test", "last_name": "Student", "period": "1"})
    result = commit_enrollment_edit(plan_enrollment_edit(tmp_path, CLASS, YEAR, change),
                                    change, confirmed=True)
    update = StudentRosterChange("update", "s1", {"period": "2"})
    result = commit_enrollment_edit(plan_enrollment_edit(tmp_path, CLASS, YEAR, update),
                                    update, confirmed=True)
    history = read_history(tmp_path, result.scope)
    assert [r.kind for r in history.records] == ["baseline", "transition", "checkpoint"]


def test_legacy_write_does_not_certify_and_blocks_opt_in(tmp_path: Path) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    candidate = roster("s1")
    preview = plan_enrollment_import(tmp_path, CLASS, YEAR, candidate)
    external_roster(tmp_path, candidate)
    with pytest.raises(EnrollmentHistoryError):
        commit_enrollment_import(preview, candidate, confirmed=True)
    with pytest.raises(EnrollmentHistoryError):
        plan_enrollment_import(tmp_path, CLASS, YEAR, roster("s2"))
    assert len(read_history(tmp_path, preview.baseline.scope).records) == 1


def test_partial_outcome_retains_unresolved_preparation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    candidate = roster("s1")
    preview = plan_enrollment_import(tmp_path, CLASS, YEAR, candidate)

    def fail(*args: object, **kwargs: object) -> None:
        raise OSError("injected failure")

    monkeypatch.setattr("pds_core.enrollment_history.finalize_live_transition_locked", fail)
    with pytest.raises(EnrollmentCommitError) as caught:
        commit_enrollment_import(preview, candidate, confirmed=True)
    assert caught.value.outcome == "roster_committed_history_uncertain"
    inventory = read_history(tmp_path, preview.baseline.scope)
    assert len(inventory.records) == 1
    assert inventory.pending is not None
    recovery = plan_enrollment_recovery(tmp_path, CLASS, YEAR)
    with pytest.raises(EnrollmentHistoryError):
        cleanup_enrollment_recovery(recovery, confirmed=True)
    assert read_history(tmp_path, preview.baseline.scope) == inventory
