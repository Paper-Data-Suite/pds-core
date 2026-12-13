"""Reviewed recovery preserves unresolved intent without certifying its change."""
from pathlib import Path

import pytest

from pds_core._enrollment_history import EnrollmentHistoryError
from pds_core._enrollment_history_storage import read_history
from pds_core.classes import write_class_roster
from pds_core.enrollment_history import (
    EnrollmentCommitError, commit_enrollment_import, commit_enrollment_rebaseline,
    plan_enrollment_import, plan_enrollment_recovery,
)
from tests.test_issue256_enrollment_transactions import CLASS, YEAR, establish, roster, setup_class


def test_reviewed_rebaseline_after_legacy_change(tmp_path: Path) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    write_class_roster(tmp_path, roster("s1"), overwrite=True)
    review = plan_enrollment_recovery(tmp_path, CLASS, YEAR)
    with pytest.raises(EnrollmentHistoryError):
        commit_enrollment_rebaseline(review, confirmed=False)
    result = commit_enrollment_rebaseline(review, confirmed=True)
    history = read_history(tmp_path, result.scope)
    assert [item.kind for item in history.records] == ["baseline", "rebaseline"]
    assert history.records[-1].removals == ()
    assert history.pending is None


def test_ambiguous_intent_preserved_on_rebaseline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    setup_class(tmp_path)
    establish(tmp_path)
    candidate = roster("s1")
    preview = plan_enrollment_import(tmp_path, CLASS, YEAR, candidate)
    with monkeypatch.context() as patch:
        def fail(*args: object, **kwargs: object) -> None:
            raise OSError("injected interruption")
        patch.setattr("pds_core.enrollment_history.finalize_live_transition_locked", fail)
        with pytest.raises(EnrollmentCommitError):
            commit_enrollment_import(preview, candidate, confirmed=True)
    original = read_history(tmp_path, preview.baseline.scope)
    assert original.pending is not None
    review = plan_enrollment_recovery(tmp_path, CLASS, YEAR)
    receipt = commit_enrollment_rebaseline(review, confirmed=True)
    history = read_history(tmp_path, receipt.scope)
    assert history.pending is None
    assert history.abandoned == (original.pending,)
    assert history.records[:-1] == original.records
    assert history.records[-1].kind == "rebaseline"
    assert history.records[-1].removals == ()
    follow = roster("s1", "s3")
    result = commit_enrollment_import(plan_enrollment_import(tmp_path, CLASS, YEAR, follow),
                                      follow, confirmed=True)
    assert read_history(tmp_path, result.scope).abandoned == history.abandoned
