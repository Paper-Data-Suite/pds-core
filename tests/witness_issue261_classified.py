"""Lab-only classified observation. Keep the original #256 witness intact."""
from pathlib import Path

import pytest

from pds_core._enrollment_history import EnrollmentHistoryError
from pds_core.enrollment_history import (
    EnrollmentCommitError,
    commit_enrollment_import,
    plan_enrollment_import,
)
from tests.witness_issue261_exact import CLASS, YEAR, change_bytes, prepare, roster


def _snapshot(root: Path) -> dict[Path, bytes | None]:
    return {p: p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


def test_classified_raw_drift(tmp_path: Path) -> None:
    path = prepare(tmp_path, True)
    proposal = roster("s1")
    review = plan_enrollment_import(tmp_path, CLASS, YEAR, proposal)
    change_bytes(path)
    before = _snapshot(tmp_path)
    assert plan_enrollment_import(
        tmp_path, CLASS, YEAR, proposal,
    ).baseline.current == review.baseline.current
    try:
        receipt = commit_enrollment_import(review, proposal, confirmed=True)
    except EnrollmentCommitError as error:
        outcome = f"uncertain/{error.outcome}"
    except EnrollmentHistoryError:
        outcome = "refused"
    else:
        outcome = "stale_commit" if receipt.outcome == "committed" else f"unexpected/{receipt.outcome}"
    after = _snapshot(tmp_path)
    print(f"CLASSIFICATION={outcome} roster_changed={after[path] != before[path]} "
          f"inventory_changed={after != before} new_entries={len(after.keys() - before.keys())}")
    if outcome != "refused":
        pytest.fail(f"Expected safe refusal, observed {outcome}")
    assert after == before
