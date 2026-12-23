"""End-to-end source checks for exact review and confirmation."""
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from pds_core import cli, reviewed_roster
from pds_core.enrollment_history import query_enrollment_membership
from pds_core.rosters import Roster, load_roster, write_roster
from tests.test_issue261_reviewed import snapshot
from tests.witness_issue261_exact import CLASS, YEAR, change_bytes, prepare, roster
from tests.witness_issue261_classified import test_classified_raw_drift as test_classified_raw_drift


def test_interruption_and_separate_restore(tmp_path: Path) -> None:
    root = tmp_path / "live"
    root.mkdir()
    target = prepare(root, True)
    unrelated = root / "unrelated.txt"
    unrelated.write_bytes(b"fictional work")
    original = snapshot(root)
    membership = query_enrollment_membership(root, CLASS, YEAR, "s2")
    assert membership.status == "current" and membership.history_head is not None
    copy = tmp_path / "synthetic_copy"
    shutil.copytree(root, copy)
    code = """
import os, sys
from pathlib import Path
import pds_core.enrollment_history as history
from pds_core.reviewed_roster import plan_reviewed_roster, commit_reviewed_roster
from tests.witness_issue261_exact import CLASS, YEAR, roster
root = Path(sys.argv[1])
proposal = roster("s1")
review = plan_reviewed_roster(root, CLASS, YEAR, proposal)
def interrupt(*args):
    os._exit(73)
history.finalize_live_transition_locked = interrupt
commit_reviewed_roster(review, root, CLASS, YEAR, proposal, confirmed=True)
"""
    child = subprocess.run(
        [sys.executable, "-c", code, str(root)], cwd=Path(__file__).resolve().parents[1],
        capture_output=True, timeout=60, check=False,
    )
    assert child.returncode == 73, child.stderr.decode(errors="replace")
    interrupted = snapshot(root)
    assert target.read_bytes() != original[target]
    assert unrelated.read_bytes() == original[unrelated]
    result = query_enrollment_membership(root, CLASS, YEAR, "s2")
    assert result.status == "conflicted" and result.current_presence is False
    with pytest.raises(reviewed_roster.RosterReviewError, match="pending"):
        reviewed_roster.plan_reviewed_roster(root, CLASS, YEAR, roster("s1"))

    restored = tmp_path / "restored"
    shutil.copytree(copy, restored)
    observed = query_enrollment_membership(restored, CLASS, YEAR, "s2")
    assert observed == membership
    assert snapshot(restored) == {restored / p.relative_to(root): v for p, v in original.items()}
    assert snapshot(root) == interrupted


@pytest.mark.parametrize("tracked", [True, False])
@pytest.mark.parametrize("mode", ["edit", "reorder", "cancel", "source", "target", "mixed", "uncertain"])
def test_review_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tracked: bool, mode: str) -> None:
    target = prepare(tmp_path, tracked)
    source = tmp_path / "input.csv"
    flag = "--candidate-csv"
    if mode == "edit":
        flag = "--change-file"
        source.write_text(json.dumps({
            "schema_version": "1", "operation": "remove", "student_id": "s2",
        }), encoding="utf-8")
    else:
        proposal = roster("s3") if mode == "mixed" else roster("s2", "s1")
        write_roster(source, proposal)
    before = snapshot(tmp_path)

    class Confirmation:
        def readline(self, size: int = -1) -> str:
            if mode in {"source", "target"}:
                changed = source if mode == "source" else target
                change_bytes(changed)
                before[changed] = changed.read_bytes()
            return "stop" if mode == "cancel" else "CONFIRM"

    if mode == "uncertain":
        def fail(path: Path, value: Roster, *, overwrite: bool) -> None:
            raise OSError("private detail")

        monkeypatch.setattr(
            "pds_core.enrollment_history._write_roster_unlocked" if tracked
            else "pds_core.reviewed_roster._write_roster_unlocked", fail,
        )
    monkeypatch.setattr(sys, "stdin", Confirmation())
    out, err = StringIO(), StringIO()
    status = cli._run([
        "--workspace", str(tmp_path), "roster", "review", CLASS, "--year", YEAR,
        flag, str(source), "--format", "json",
    ], stdout=out, stderr=err)
    response = json.loads(out.getvalue())
    assert "Student" not in out.getvalue() and "private detail" not in out.getvalue()
    if mode in {"reorder", "edit"}:
        assert status == 0 and response["data"]["outcome"] == "committed"
        ids = [row.student_id for row in load_roster(target).students]
        assert ids == (["s1"] if mode == "edit" else ["s2", "s1"])
        assert f"Row order changed: {mode == 'reorder'}" in err.getvalue()
        review = reviewed_roster.plan_reviewed_roster(tmp_path, CLASS, YEAR, roster(*ids))
        assert (review.baseline.history_head is not None) == tracked
    elif mode == "uncertain":
        assert status == 7 and response["error"]["code"] == "roster_review.roster_uncertain"
        assert target.read_bytes() == before[target]
    else:
        assert snapshot(tmp_path) == before
        if mode == "cancel":
            assert status == 0 and response["data"]["outcome"] == "cancelled"
        else:
            reason = "identity" if mode == "mixed" else "stale"
            assert status == 4 and response["error"]["code"] == f"roster_review.{reason}"
