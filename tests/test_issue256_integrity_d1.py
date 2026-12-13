"""D1 adversarial qualification: synthetic data only, no live workspaces."""
from __future__ import annotations

import csv
import os
import shutil
import subprocess
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest

import pds_core.enrollment_history as history
import pds_core._enrollment_history_storage as storage
from pds_core._enrollment_history import EnrollmentHistoryError, record_bytes, record_digest
from pds_core._roster_write_lock import RosterWriteLockConflictError, roster_write_lock_path
from pds_core.class_metadata import create_class_metadata, write_class_metadata_for_class
from pds_core.classes import load_class_roster, write_class_roster
from pds_core.roster_edits import StudentRosterChange, StudentRosterEditValidationError
from pds_core.rosters import Roster, _write_roster_unlocked, create_roster, write_roster
from pds_core.routes import class_roster_path
from tests.test_issue256_enrollment_transactions import CLASS, YEAR, establish, roster, setup_class


def snapshot(root: Path) -> dict[str, bytes]:
    return {str(path.relative_to(root)): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def query(root: Path, student: str = "s2") -> history.EnrollmentMembership:
    return history.query_enrollment_membership(root, CLASS, YEAR, student)


def review_drop(root: Path) -> history.EnrollmentMutationReview:
    return history.plan_enrollment_import(root, CLASS, YEAR, roster("s1"))


def test_candidate_capacity_refused_before_prepare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    candidate = roster("s1", "s3")
    review = history.plan_enrollment_import(tmp_path, CLASS, YEAR, candidate)
    before = snapshot(tmp_path)
    # Fit the existing roster, but not the newly supplied candidate.
    candidate = create_roster(CLASS, [
        {"student_id": "s1", "first_name": "A" * 200, "last_name": "Test", "period": "1"},
        {"student_id": "s3", "first_name": "Test", "last_name": "Test", "period": "1"},
    ])
    monkeypatch.setattr(history, "_MAX_ROSTER_BYTES", 180)
    with pytest.raises(EnrollmentHistoryError, match="Candidate roster exceeds"):
        history.plan_enrollment_import(tmp_path, CLASS, YEAR, candidate)
    with pytest.raises(EnrollmentHistoryError, match="Candidate roster exceeds"):
        history.commit_enrollment_import(review, candidate, confirmed=True)
    assert snapshot(tmp_path) == before


def test_candidate_csv_field_limit_refused(tmp_path: Path) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    candidate = create_roster(CLASS, [
        {"student_id": "s1", "first_name": "A" * (csv.field_size_limit() + 1),
         "last_name": "Test", "period": "1"},
    ])
    before = snapshot(tmp_path)
    with pytest.raises(EnrollmentHistoryError, match="CSV reader limits"):
        history.plan_enrollment_import(tmp_path, CLASS, YEAR, candidate)
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("boundary", ["prepare", "writer_before", "writer_after", "final_cleanup"])
def test_transaction_fault_boundaries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                      boundary: str) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    review = review_drop(tmp_path)

    def fail(*args: object, **kwargs: object) -> None:
        raise OSError("synthetic boundary fault")

    def write_then_fail(path: str | Path, roster: Roster, *, overwrite: bool = False) -> None:
        _write_roster_unlocked(path, roster, overwrite=overwrite)
        raise OSError("synthetic post-replacement fault")

    with monkeypatch.context() as patch:
        if boundary == "prepare":
            patch.setattr(history, "prepare_transition_locked", fail)
        elif boundary == "writer_before":
            patch.setattr(history, "_write_roster_unlocked", fail)
        elif boundary == "writer_after":
            patch.setattr(history, "_write_roster_unlocked", write_then_fail)
        else:
            patch.setattr(storage, "cleanup_finalized_preparation_locked", fail)
        with pytest.raises(history.EnrollmentCommitError) as caught:
            history.commit_enrollment_import(review, roster("s1"), confirmed=True)
    expected = {"prepare": "history_uncertain", "writer_before": "roster_uncertain",
                "writer_after": "roster_uncertain",
                "final_cleanup": "roster_committed_history_uncertain"}
    assert caught.value.outcome == expected[boundary]
    inventory = storage.read_history(tmp_path, review.baseline.scope)
    ids = tuple(s.student_id for s in load_class_roster(tmp_path, CLASS).students)
    if boundary == "prepare":
        assert inventory.pending is None and len(inventory.records) == 1
        assert ids == ("s1", "s2") and query(tmp_path).status == "current"
        return
    assert inventory.pending is not None
    assert query(tmp_path).status == "conflicted"
    recovery = history.plan_enrollment_recovery(tmp_path, CLASS, YEAR)
    if boundary == "final_cleanup":
        assert inventory.pending_matches_finalized
        history.cleanup_enrollment_recovery(recovery, confirmed=True)
        assert query(tmp_path).status == "historically_verified"
    else:
        assert len(inventory.records) == 1
        assert ids == (("s1", "s2") if boundary == "writer_before" else ("s1",))
        before = snapshot(tmp_path)
        with pytest.raises(EnrollmentHistoryError):
            history.cleanup_enrollment_recovery(recovery, confirmed=True)
        assert snapshot(tmp_path) == before
        history.commit_enrollment_rebaseline(recovery, confirmed=True)
        recovered = storage.read_history(tmp_path, review.baseline.scope)
        assert recovered.records[-1].kind == "rebaseline"
        assert recovered.abandoned == (inventory.pending,)
        assert recovered.records[-1].removals == ()


@pytest.mark.parametrize("boundary", ["archive", "rebaseline", "cleanup"])
def test_rebaseline_fault_boundaries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                     boundary: str) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    review = review_drop(tmp_path)

    def fail(*args: object, **kwargs: object) -> None:
        raise OSError("synthetic fault")

    with monkeypatch.context() as patch:
        patch.setattr(history, "finalize_live_transition_locked", fail)
        with pytest.raises(history.EnrollmentCommitError):
            history.commit_enrollment_import(review, roster("s1"), confirmed=True)
    original = storage.read_history(tmp_path, review.baseline.scope)
    assert original.pending is not None
    recovery = history.plan_enrollment_recovery(tmp_path, CLASS, YEAR)
    publish = storage._publish

    def interrupted_publish(path: Path, content: bytes) -> None:
        if (boundary == "archive" and path.name.startswith("abandoned-")
                or boundary == "rebaseline" and path.name.startswith("00001-")):
            raise OSError("synthetic publication fault")
        publish(path, content)

    with monkeypatch.context() as patch:
        patch.setattr(storage, "_publish", interrupted_publish)
        if boundary == "cleanup":
            patch.setattr(storage, "cleanup_abandoned_preparation_locked", fail)
        with pytest.raises(history.EnrollmentCommitError):
            history.commit_enrollment_rebaseline(recovery, confirmed=True)
    assert query(tmp_path).status == "conflicted"
    fresh = history.plan_enrollment_recovery(tmp_path, CLASS, YEAR)
    if boundary == "cleanup":
        history.cleanup_enrollment_recovery(fresh, confirmed=True)
    else:
        history.commit_enrollment_rebaseline(fresh, confirmed=True)
    recovered = storage.read_history(tmp_path, review.baseline.scope)
    assert recovered.abandoned == (original.pending,)
    assert recovered.records[:-1] == original.records
    assert recovered.pending is None and recovered.records[-1].kind == "rebaseline"
    assert recovered.records[-1].removals == ()


@pytest.mark.parametrize("order", ["metadata_first", "roster_first"])
def test_legacy_pair_scope_change_never_adopts_old_history(tmp_path: Path, order: str) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    review = review_drop(tmp_path)
    original = storage.read_history(tmp_path, review.baseline.scope)
    metadata = create_class_metadata(CLASS, "2027-2028",
                                     created_at=review.baseline.scope.class_created_at)
    if order == "metadata_first":
        write_class_metadata_for_class(tmp_path, metadata, overwrite=True)
        assert query(tmp_path).current_presence is None
        assert history.query_enrollment_membership(tmp_path, CLASS, "2027-2028", "s2").status == "conflicted"
        write_class_roster(tmp_path, roster("s3"), overwrite=True)
    else:
        write_class_roster(tmp_path, roster("s3"), overwrite=True)
        assert query(tmp_path).status == "conflicted"
        write_class_metadata_for_class(tmp_path, metadata, overwrite=True)
    before = snapshot(tmp_path)
    with pytest.raises(EnrollmentHistoryError):
        history.plan_enrollment_baseline(tmp_path, CLASS, "2027-2028")
    with pytest.raises(EnrollmentHistoryError):
        history.commit_enrollment_import(review, roster("s1"), confirmed=True)
    assert history.query_enrollment_membership(tmp_path, CLASS, "2027-2028", "s2").status == "conflicted"
    assert storage.read_history(tmp_path, review.baseline.scope) == original
    assert snapshot(tmp_path) == before


def test_same_year_new_incarnation_and_read_only_conflict(tmp_path: Path) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    metadata = create_class_metadata(CLASS, YEAR,
                                     created_at=datetime(2026, 10, 1, tzinfo=timezone.utc))
    write_class_metadata_for_class(tmp_path, metadata, overwrite=True)
    before = snapshot(tmp_path)
    result = query(tmp_path)
    assert result.status == "conflicted" and result.current_presence is True
    assert result.evidence_digest is None
    with pytest.raises(EnrollmentHistoryError):
        history.plan_enrollment_baseline(tmp_path, CLASS, YEAR)
    assert snapshot(tmp_path) == before


def test_generic_writer_and_last_student_refusal(tmp_path: Path) -> None:
    setup_class(tmp_path, present=False)
    generic = tmp_path / "generic.csv"
    write_roster(generic, roster("s1"))
    assert not (tmp_path / "enrollment_history").exists()
    assert query(tmp_path).status == "unknown"
    write_class_roster(tmp_path, roster("s1"))
    establish(tmp_path)
    before = snapshot(tmp_path)
    with pytest.raises(StudentRosterEditValidationError):
        history.plan_enrollment_edit(tmp_path, CLASS, YEAR, StudentRosterChange("remove", "s1", {}))
    assert snapshot(tmp_path) == before


def test_fork_and_corrupt_record_preserved(tmp_path: Path) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    review = review_drop(tmp_path)
    receipt = history.commit_enrollment_import(review, roster("s1"), confirmed=True)
    inventory = storage.read_history(tmp_path, receipt.scope)
    assert inventory.head is not None
    fork = replace(inventory.head, operation_id="different_op")
    folder = tmp_path / "classes" / CLASS / "enrollment_history"
    fork_path = folder / f"00001-{record_digest(fork)}.json"
    fork_path.write_bytes(record_bytes(fork))
    before = snapshot(tmp_path)
    assert query(tmp_path).status == "conflicted"
    assert snapshot(tmp_path) == before
    fork_path.unlink()
    final = folder / f"00001-{receipt.history_head}.json"
    final.write_bytes(b"{}")
    before = snapshot(tmp_path)
    assert query(tmp_path, "s1").current_presence is True
    assert query(tmp_path).status == "conflicted"
    assert snapshot(tmp_path) == before


def test_process_death_preserves_intent_and_stale_lock(tmp_path: Path) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    # Kill a real child after the CSV writer returns, before finalization.
    code = """
import os, sys
from pathlib import Path
import pds_core.enrollment_history as h
from tests.test_issue256_enrollment_transactions import CLASS, YEAR, roster
root = Path(sys.argv[1])
candidate = roster("s1")
review = h.plan_enrollment_import(root, CLASS, YEAR, candidate)
original = h._write_roster_unlocked
def crash(*args, **kwargs):
    original(*args, **kwargs)
    os._exit(73)
h._write_roster_unlocked = crash
h.commit_enrollment_import(review, candidate, confirmed=True)
"""
    child = subprocess.run([sys.executable, "-c", code, str(tmp_path)],
                           cwd=Path(__file__).resolve().parents[1],
                           capture_output=True, timeout=60, check=False)
    assert child.returncode == 73, child.stderr.decode(errors="replace")
    lock = roster_write_lock_path(class_roster_path(tmp_path, CLASS))
    assert lock.exists()
    before = snapshot(tmp_path)
    assert query(tmp_path).status == "conflicted"
    review = history.plan_enrollment_recovery(tmp_path, CLASS, YEAR)
    with pytest.raises(RosterWriteLockConflictError):
        history.commit_enrollment_rebaseline(review, confirmed=True)
    assert snapshot(tmp_path) == before
    # Only the test owns the synthetic workspace and has joined the dead child.
    lock.unlink()
    history.commit_enrollment_rebaseline(review, confirmed=True)
    assert query(tmp_path).status == "historically_verified"
    assert query(tmp_path).coverage_gaps == 1


def test_redirected_history_native_path(tmp_path: Path) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    folder = tmp_path / "classes" / CLASS / "enrollment_history"
    destination = tmp_path / "redirect_target"
    folder.rename(destination)
    before = snapshot(destination)
    try:
        if os.name == "nt":
            result = subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(folder), str(destination)],
                                    capture_output=True, check=False, timeout=20)
            assert result.returncode == 0, result.stderr.decode(errors="replace")
        else:
            folder.symlink_to(destination, target_is_directory=True)
        assert query(tmp_path).status == "conflicted"
        assert snapshot(destination) == before
    finally:
        if folder.exists():
            if os.name == "nt":
                folder.rmdir()
            else:
                folder.unlink()
        if destination.exists():
            shutil.move(str(destination), str(folder))
