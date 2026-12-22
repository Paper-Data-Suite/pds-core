"""Fictional active-year cases for independent #261 admission."""
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

import pds_core.enrollment_history as history
import pds_core.reviewed_roster as writer
import pds_core._enrollment_history_storage as storage
from pds_core._enrollment_history import EnrollmentHistoryError
from pds_core._enrollment_history_storage import read_history
from pds_core._roster_write_lock import acquire_roster_write_lock
from pds_core.roster_edits import StudentRosterChange
from pds_core.rosters import Roster
from tests.witness_issue261_exact import CLASS, YEAR, change_bytes, prepare, roster


def snapshot(root: Path) -> dict[Path, bytes | None]:
    return {p: p.read_bytes() if p.is_file() else None for p in root.rglob("*")}


def test_baseline_at_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = prepare(tmp_path, False)
    proposal = roster("s1")
    review = writer.plan_reviewed_roster(tmp_path, CLASS, YEAR, proposal)
    intervention: dict[Path, bytes | None] = {}

    @contextmanager
    def competing_writer(target: Path) -> Iterator[None]:
        assert target == path
        baseline = history.plan_enrollment_baseline(tmp_path, CLASS, YEAR)
        history.commit_enrollment_baseline(baseline, confirmed=True)
        intervention.update(snapshot(tmp_path))
        del intervention[tmp_path / ".school-year.write.lock"]
        with acquire_roster_write_lock(target):
            yield

    monkeypatch.setattr(writer, "acquire_roster_write_lock", competing_writer)
    with pytest.raises(writer.RosterReviewError) as refusal:
        writer.commit_reviewed_roster(review, tmp_path, CLASS, YEAR, proposal, confirmed=True)
    assert refusal.value.reason == "stale"
    assert intervention == snapshot(tmp_path)
    for sid in ("s1", "s2"):
        member = history.query_enrollment_membership(tmp_path, CLASS, YEAR, sid)
        assert (member.status, member.history_integrity) == ("current", "coherent")


@pytest.mark.parametrize("tracked", [False, True])
@pytest.mark.parametrize("case", [
    "raw", "metadata", "recreate", "year", "payload", "target", "workspace",
    "roster-lock", "year-lock", "history", "cancel", "identical",
])
def test_refusal_or_noop(tmp_path: Path, tracked: bool, case: str) -> None:
    path = prepare(tmp_path, tracked)
    candidate = roster("s1", "s2") if case == "identical" else roster("s1")
    review = writer.plan_reviewed_roster(tmp_path, CLASS, YEAR, candidate)
    root, target = tmp_path, CLASS
    if case == "raw":
        change_bytes(path)
    elif case == "metadata":
        metadata = path.with_name("class.json")
        metadata.write_bytes(metadata.read_bytes() + b" ")
    elif case == "recreate":
        old = path.parent.rename(tmp_path / "previous")
        path.parent.mkdir()
        for entry in old.iterdir():
            entry.rename(path.parent / entry.name)
    elif case == "year":
        state = tmp_path / "settings" / "school_year.json"
        state.write_bytes(state.read_bytes() + b" ")
    elif case == "payload":
        candidate = roster("s2")
    elif case == "target":
        target = "another"
    elif case == "workspace":
        root = tmp_path / "another"
    elif case == "roster-lock":
        path.with_name(".roster.write.lock").touch()
    elif case == "year-lock":
        (tmp_path / ".school-year.write.lock").touch()
    elif case == "history":
        if tracked:
            for proposal in (roster("s2"), roster("s1", "s2")):
                plan = history.plan_enrollment_import(tmp_path, CLASS, YEAR, proposal)
                history.commit_enrollment_import(plan, proposal, confirmed=True)
        else:
            baseline = history.plan_enrollment_baseline(tmp_path, CLASS, YEAR)
            history.commit_enrollment_baseline(baseline, confirmed=True)
    before = snapshot(tmp_path)
    if case in {"cancel", "identical"}:
        receipt = writer.commit_reviewed_roster(
            review, root, target, YEAR, candidate, confirmed=case != "cancel",
        )
        assert receipt.outcome == ("cancelled" if case == "cancel" else "no_change")
    else:
        with pytest.raises(writer.RosterReviewError):
            writer.commit_reviewed_roster(review, root, target, YEAR, candidate, confirmed=True)
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("tracked", [False, True])
@pytest.mark.parametrize("case", ["drop", "period", "order", "spelling", "add"])
def test_publication(tmp_path: Path, tracked: bool, case: str) -> None:
    path = prepare(tmp_path, tracked)
    before = snapshot(tmp_path)
    proposals: dict[str, Roster | StudentRosterChange] = {
        "drop": roster("s1"),
        "add": StudentRosterChange("add", "s3", {
            "first_name": "Another", "last_name": "Example", "period": "1",
        }),
        "period": StudentRosterChange("update", "s1", {"period": "2"}),
        "spelling": StudentRosterChange("update", "s1", {"first_name": "Example"}),
        "order": roster("s2", "s1"),
    }
    proposal = proposals[case]
    review = writer.plan_reviewed_roster(tmp_path, CLASS, YEAR, proposal)
    assert snapshot(tmp_path) == before
    result = writer.commit_reviewed_roster(review, tmp_path, CLASS, YEAR, proposal, confirmed=True)
    assert result.outcome == "committed"
    after = snapshot(tmp_path)
    assert after[path] != before[path]
    assert all(after[p] == value for p, value in before.items() if p != path)
    member = history.query_enrollment_membership(tmp_path, CLASS, YEAR, "s2")
    assert member.current_presence is (case != "drop")
    assert member.status == (
        "current" if case != "drop" else "historically_verified" if tracked else "unknown"
    )
    if tracked:
        assert len(after.keys() - before.keys()) == 1
        first, second = read_history(tmp_path, review.baseline.scope).records
        assert first.kind == "baseline"
        assert second.kind == ("transition" if case in {"drop", "add"} else "checkpoint")
        assert second.removals == (("s2",) if case == "drop" else ())
        assert second.additions == (("s3",) if case == "add" else ())
        assert member.history_head == result.history_head
    else:
        assert after.keys() == before.keys()
        assert result.history_head is None
        assert member.history_integrity == "not_established"
    if case == "add":
        assert history.query_enrollment_membership(tmp_path, CLASS, YEAR, "s3").status == "current"
    assert snapshot(tmp_path) == after


@pytest.mark.parametrize("case", ["empty", "corrupt", "metadata-only", "orphan", "conflict", "identity"])
def test_unsafe_state(tmp_path: Path, case: str) -> None:
    path = prepare(tmp_path, case == "conflict")
    if case == "metadata-only":
        path.unlink()
    elif case == "orphan":
        path.with_name("class.json").unlink()
    elif case == "conflict":
        path.write_bytes(path.read_bytes().replace(b"s2", b"s3"))
    elif case != "identity":
        ledger = path.with_name("enrollment_history")
        ledger.mkdir()
        if case == "corrupt":
            (ledger / "pending.json").write_bytes(b"{")
    before = snapshot(tmp_path)
    with pytest.raises(writer.RosterReviewError):
        writer.plan_reviewed_roster(tmp_path, CLASS, YEAR, roster("s3" if case == "identity" else "s1"))
    assert snapshot(tmp_path) == before


def test_denied_history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = prepare(tmp_path, False)
    before = snapshot(tmp_path)

    def denied(item: Path) -> int:
        if item == path.with_name("enrollment_history"):
            raise PermissionError("synthetic denial")
        return 0

    monkeypatch.setattr(writer, "_attributes", denied)
    with pytest.raises(writer.RosterReviewError) as result:
        writer.plan_reviewed_roster(tmp_path, CLASS, YEAR, roster("s1"))
    assert result.value.reason == "unavailable"
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("case", ["ancestor", "root", "metadata", "roster", "ledger", "record"])
def test_simulated_custody(tmp_path: Path, case: str, monkeypatch: pytest.MonkeyPatch) -> None:
    path = prepare(tmp_path, True)
    ledger = path.with_name("enrollment_history")
    target = {
        "ancestor": tmp_path.parent, "root": tmp_path, "metadata": path.with_name("class.json"),
        "roster": path, "ledger": ledger, "record": next(ledger.iterdir()),
    }[case]
    proposal = roster("s1")
    review = writer.plan_reviewed_roster(tmp_path, CLASS, YEAR, proposal)
    before = snapshot(tmp_path)
    for flag in (0x400, 0x1000, 0x40000, 0x400000):
        def attributes(item: Path, value: int = flag) -> int:
            return value if item == target else 0
        monkeypatch.setattr(writer, "_attributes", attributes)
        with pytest.raises(writer.RosterReviewError, match="local"):
            writer.commit_reviewed_roster(review, tmp_path, CLASS, YEAR, proposal, confirmed=True)
        assert snapshot(tmp_path) == before


@pytest.mark.parametrize("point", ["prepare", "roster", "finalize", "untracked"])
def test_interruption(tmp_path: Path, point: str, monkeypatch: pytest.MonkeyPatch) -> None:
    path = prepare(tmp_path, point != "untracked")
    proposal = roster("s1")
    review = writer.plan_reviewed_roster(tmp_path, CLASS, YEAR, proposal)
    before = snapshot(tmp_path)

    def interrupt(*args: object, **kwargs: object) -> None:
        raise OSError("synthetic interruption")

    names = {
        "prepare": "prepare_transition_locked", "roster": "_write_roster_unlocked",
        "finalize": "finalize_live_transition_locked", "untracked": "_write_roster_unlocked",
    }
    monkeypatch.setattr(writer if point == "untracked" else history, names[point], interrupt)
    with pytest.raises(history.EnrollmentCommitError) as failure:
        writer.commit_reviewed_roster(review, tmp_path, CLASS, YEAR, proposal, confirmed=True)
    assert failure.value.outcome == {
        "prepare": "history_uncertain", "roster": "roster_uncertain",
        "finalize": "roster_committed_history_uncertain", "untracked": "roster_uncertain",
    }[point]
    after = snapshot(tmp_path)
    if point in {"prepare", "untracked"}:
        assert before == after
    else:
        assert after.keys() - before.keys() == {path.parent / "enrollment_history" / "pending.json"}
        assert (before[path] != after[path]) is (point == "finalize")
        with pytest.raises(writer.RosterReviewError):
            writer.plan_reviewed_roster(tmp_path, CLASS, YEAR, proposal)
        assert snapshot(tmp_path) == after


def test_finalized_before_cleanup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = prepare(tmp_path, True)
    proposal = roster("s1")
    review = writer.plan_reviewed_roster(tmp_path, CLASS, YEAR, proposal)

    def interrupt(*args: object) -> None:
        raise OSError("synthetic interruption")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "cleanup_finalized_preparation_locked", interrupt)
        with pytest.raises(history.EnrollmentCommitError) as result:
            writer.commit_reviewed_roster(review, tmp_path, CLASS, YEAR, proposal, confirmed=True)
        assert result.value.outcome == "roster_committed_history_uncertain"
    pending = path.parent / "enrollment_history" / "pending.json"
    before = snapshot(tmp_path)
    assert read_history(tmp_path, review.baseline.scope).pending_matches_finalized
    recovery = history.plan_enrollment_recovery(tmp_path, CLASS, YEAR)
    with pytest.raises(EnrollmentHistoryError):
        history.cleanup_enrollment_recovery(recovery, confirmed=False)
    assert snapshot(tmp_path) == before
    history.cleanup_enrollment_recovery(recovery, confirmed=True)
    del before[pending]
    assert snapshot(tmp_path) == before
    assert history.query_enrollment_membership(tmp_path, CLASS, YEAR, "s2").status == "historically_verified"
