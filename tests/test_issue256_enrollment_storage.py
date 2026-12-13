"""Synthetic filesystem-boundary tests for enrollment storage."""
from datetime import datetime, timezone
from pathlib import Path

import pytest

from pds_core._enrollment_history import (
    EnrollmentHistoryError,
    EnrollmentRecord,
    EnrollmentScope,
    MembershipState,
    record_bytes,
    record_digest,
)
from pds_core._enrollment_history_storage import (
    HistoryInventory,
    cleanup_finalized_preparation_locked,
    finalize_live_transition_locked,
    prepare_transition_locked,
    read_history,
    write_baseline_locked,
)

NOW = datetime(2026, 9, 1, tzinfo=timezone.utc)
SCOPE = EnrollmentScope("synthetic", "2026-2027", NOW)


def setup_class(root: Path) -> tuple[Path, EnrollmentRecord, EnrollmentRecord]:
    folder = root / "classes" / SCOPE.class_id
    folder.mkdir(parents=True)
    before = MembershipState("roster-state-v1:sha256:" + "a" * 64, ("s1", "s2"))
    after = MembershipState("roster-state-v1:sha256:" + "b" * 64, ("s1",))
    baseline = EnrollmentRecord(SCOPE, 0, "op0", NOW, "baseline", None, None, before)
    change = EnrollmentRecord(SCOPE, 1, "op1", NOW, "transition",
                              record_digest(baseline), before, after)
    return folder / "enrollment_history", baseline, change


def test_create_prepare_finalize(tmp_path: Path) -> None:
    path, baseline, change = setup_class(tmp_path)
    assert read_history(tmp_path, SCOPE) == HistoryInventory()
    assert not path.exists()
    write_baseline_locked(tmp_path, baseline)
    prepare_transition_locked(tmp_path, change)
    assert read_history(tmp_path, SCOPE) == HistoryInventory((baseline,), change)
    assert (path / "pending.json").is_file()
    finalize_live_transition_locked(tmp_path, change)
    assert read_history(tmp_path, SCOPE) == HistoryInventory((baseline, change))
    assert not (path / "pending.json").exists()


def test_unresolved_preparation_not_removed_or_overwritten(tmp_path: Path) -> None:
    path, baseline, change = setup_class(tmp_path)
    write_baseline_locked(tmp_path, baseline)
    prepare_transition_locked(tmp_path, change)
    with pytest.raises(EnrollmentHistoryError):
        cleanup_finalized_preparation_locked(tmp_path, change)
    with pytest.raises(EnrollmentHistoryError):
        prepare_transition_locked(tmp_path, change)
    with pytest.raises(EnrollmentHistoryError):
        write_baseline_locked(tmp_path, baseline)
    assert (path / "pending.json").read_bytes() == record_bytes(change)


def test_exact_finalized_preparation_cleanup(tmp_path: Path) -> None:
    path, baseline, change = setup_class(tmp_path)
    write_baseline_locked(tmp_path, baseline)
    prepare_transition_locked(tmp_path, change)
    # Simulate an interruption after publication but before cleanup.
    (path / f"00001-{record_digest(change)}.json").write_bytes(record_bytes(change))
    assert read_history(tmp_path, SCOPE).pending_matches_finalized
    cleanup_finalized_preparation_locked(tmp_path, change)
    assert read_history(tmp_path, SCOPE) == HistoryInventory((baseline, change))


def test_filename_digest_and_unexpected_entry_fail_closed(tmp_path: Path) -> None:
    path, baseline, _ = setup_class(tmp_path)
    write_baseline_locked(tmp_path, baseline)
    unknown = path / "sync-conflict.json"
    unknown.write_bytes(b"{}")
    with pytest.raises(EnrollmentHistoryError):
        read_history(tmp_path, SCOPE)
    unknown.unlink()
    final = path / f"00000-{record_digest(baseline)}.json"
    final.rename(path / ("00000-" + "0" * 64 + ".json"))
    with pytest.raises(EnrollmentHistoryError):
        read_history(tmp_path, SCOPE)


def test_failed_final_publication_retains_pending(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path, baseline, change = setup_class(tmp_path)
    write_baseline_locked(tmp_path, baseline)
    prepare_transition_locked(tmp_path, change)

    def fail_link(*args: object, **kwargs: object) -> None:
        raise OSError("injected publication failure")

    monkeypatch.setattr("pds_core._enrollment_history_storage.os.link", fail_link)
    with pytest.raises(EnrollmentHistoryError):
        finalize_live_transition_locked(tmp_path, change)
    assert read_history(tmp_path, SCOPE) == HistoryInventory((baseline,), change)
    assert (path / "pending.json").exists()


def test_reject_redirected_history_directory(tmp_path: Path) -> None:
    path, _, _ = setup_class(tmp_path)
    other = tmp_path / "elsewhere"
    other.mkdir()
    try:
        path.symlink_to(other, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symbolic links unavailable")
    with pytest.raises(EnrollmentHistoryError):
        read_history(tmp_path, SCOPE)
