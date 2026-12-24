"""Explicit, scope-bound enrollment-history administration.

Opt-in services reuse existing roster validation and locking. Legacy callers
remain unchanged. The caller must ensure exclusive classroom administration
against older, external or uncoordinated class-pair writers.
"""
from __future__ import annotations

import csv
import hashlib
import io
import stat
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from pds_core._enrollment_history import (
    EnrollmentHistoryError,
    EnrollmentRecord,
    EnrollmentScope,
    MembershipState,
    record_digest,
)
from pds_core._enrollment_history_storage import (
    HistoryInventory,
    cleanup_finalized_preparation_locked,
    cleanup_abandoned_preparation_locked,
    rebaseline_locked,
    finalize_live_transition_locked,
    prepare_transition_locked,
    read_history,
    write_baseline_locked,
)
from pds_core._roster_write_lock import acquire_roster_write_lock, roster_write_lock_path
from pds_core.class_metadata import ClassMetadataError, load_class_metadata_for_class
from pds_core.identifiers import validate_identifier
from pds_core.school_years import validate_school_year
from pds_core.roster_edits import (
    StudentRosterChange,
    StudentRosterEditError,
    _plan,
    _validated_scope,
)
from pds_core.roster_imports import (
    RosterImportCandidate,
    _canonical_roster_bytes,
    _load_current_state,
    _require_candidate_class,
    _roster_state_token,
    _validated_candidate,
)
from pds_core.rosters import Roster, RosterError, _write_roster_unlocked
from pds_core.routes import class_metadata_path


class EnrollmentCommitError(EnrollmentHistoryError):
    """An operation failed; outcome distinguishes uncertainty from known progress."""

    def __init__(
        self, message: str,
        outcome: Literal["no_change", "history_uncertain", "roster_uncertain",
                         "roster_committed_history_uncertain"],
    ) -> None:
        self.outcome = outcome
        super().__init__(message)


@dataclass(frozen=True, slots=True)
class EnrollmentReview:
    workspace_root: Path
    scope: EnrollmentScope
    metadata_digest: str
    current: MembershipState
    history_head: str | None
    pending_digest: str | None
    abandoned_digests: tuple[str, ...] = ()
    roster_digest: str | None = None


@dataclass(frozen=True, slots=True)
class EnrollmentMutationReview:
    baseline: EnrollmentReview
    candidate: MembershipState


@dataclass(frozen=True, slots=True)
class EnrollmentCommitReceipt:
    scope: EnrollmentScope
    outcome: Literal["baseline_established", "no_change", "committed",
                     "finalized_preparation_cleaned", "rebaseline_established"]
    roster_token: str
    history_head: str


def _membership(roster: Roster | None, token: str) -> MembershipState:
    ids = () if roster is None else tuple(sorted(s.student_id for s in roster.students))
    return MembershipState(token, ids)


_MAX_ROSTER_BYTES = 8 * 1024 * 1024


def _metadata_digest(path: Path) -> str:
    status = path.lstat()
    if not stat.S_ISREG(status.st_mode) or (
        getattr(status, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    ):
        raise EnrollmentHistoryError("Class metadata must be a regular nonredirected file.")
    if status.st_size > 65536:
        raise EnrollmentHistoryError("Class metadata exceeds review bound.")
    with path.open("rb") as handle:
        raw = handle.read(65537)
    if len(raw) > 65536:
        raise EnrollmentHistoryError("Class metadata exceeds review bound.")
    return hashlib.sha256(raw).hexdigest()


def _bounded_roster_state(root: Path, class_id: str) -> MembershipState:
    _, path = _validated_scope(root, class_id)
    try:
        status = path.stat()
    except FileNotFoundError:
        pass
    else:
        if not path.is_file() or status.st_size > _MAX_ROSTER_BYTES:
            raise EnrollmentHistoryError("Canonical roster exceeds review bound or is not a file.")
    roster, token = _load_current_state(root, class_id)
    return _membership(roster, token)


def _raw_digest(path: Path) -> str | None:
    """Bind review to disk bytes without changing persisted membership tokens."""
    try:
        with path.open("rb") as stream:
            data = stream.read(_MAX_ROSTER_BYTES + 1)
    except FileNotFoundError:
        return None
    except OSError as error:
        raise EnrollmentHistoryError("Cannot verify roster bytes.") from error
    if len(data) > _MAX_ROSTER_BYTES:
        raise EnrollmentHistoryError("Roster exceeds observation size bound.")
    return hashlib.sha256(data).hexdigest()


def _observe(
    workspace_root: str | Path, class_id: str, school_year: str,
) -> tuple[EnrollmentReview, HistoryInventory]:
    root, _path = _validated_scope(workspace_root, class_id)
    metadata_path = class_metadata_path(root, class_id)
    before = _metadata_digest(metadata_path)
    metadata = load_class_metadata_for_class(root, class_id)
    if metadata.school_year != school_year:
        raise EnrollmentHistoryError("Class metadata does not match requested year.")
    scope = EnrollmentScope(class_id, school_year, metadata.created_at)
    current = _bounded_roster_state(root, class_id)
    digest = _raw_digest(_path)
    inventory = read_history(root, scope)
    _validated_scope(root, class_id)
    current_again = _bounded_roster_state(root, class_id)
    if (_metadata_digest(metadata_path) != before
            or current_again != current
            or _raw_digest(_path) != digest
            or read_history(root, scope) != inventory):
        raise EnrollmentHistoryError("Class state changed during observation.")
    return EnrollmentReview(
        root, scope, before, current,
        None if inventory.head is None else record_digest(inventory.head),
        None if inventory.pending is None else record_digest(inventory.pending),
        tuple(record_digest(record) for record in inventory.abandoned),
        digest,
    ), inventory


def plan_enrollment_baseline(
    workspace_root: str | Path, class_id: str, school_year: str,
) -> EnrollmentReview:
    """Review existing membership without writing or claiming earlier membership."""
    review, inventory = _observe(workspace_root, class_id, school_year)
    if inventory != HistoryInventory():
        raise EnrollmentHistoryError("Enrollment history already exists or needs recovery.")
    return review


def _require_confirmation(confirmed: bool) -> None:
    if confirmed is not True:
        raise EnrollmentHistoryError("Explicit confirmation is required.")


def _fresh(review: EnrollmentReview) -> HistoryInventory:
    observed, inventory = _observe(
        review.workspace_root, review.scope.class_id, review.scope.school_year,
    )
    if observed != review:
        raise EnrollmentHistoryError("Reviewed enrollment state changed; review again.")
    return inventory


def _receipt(
    record: EnrollmentRecord,
    outcome: Literal["baseline_established", "no_change", "committed",
                     "finalized_preparation_cleaned", "rebaseline_established"],
) -> EnrollmentCommitReceipt:
    return EnrollmentCommitReceipt(
        record.scope, outcome, record.after.roster_token, record_digest(record),
    )


def commit_enrollment_baseline(
    review: EnrollmentReview, *, confirmed: bool, verified_local_admin: bool = False,
) -> EnrollmentCommitReceipt:
    """Establish only the explicitly reviewed current observation."""
    _require_confirmation(confirmed)
    if verified_local_admin is not True:
        raise EnrollmentHistoryError("Verify exclusive local administration before activation.")
    from pds_core.classroom_school_year_commit import SchoolYearCommitError, _local_year_lock
    root, _ = _validated_scope(review.workspace_root, review.scope.class_id)
    try:
        with _local_year_lock(root):
            return _establish_in_locked_year(review)
    except SchoolYearCommitError as error:
        raise EnrollmentHistoryError("Cannot lock the school year for establishment.") from error


def _establish_in_locked_year(review: EnrollmentReview) -> EnrollmentCommitReceipt:
    """Caller has confirmed local administration and holds the year lock."""
    root, path = _validated_scope(review.workspace_root, review.scope.class_id)
    with acquire_roster_write_lock(path):
        from pds_core.reviewed_roster import _inspect
        from pds_core.school_years import get_active_school_year
        try:
            _inspect(root, review.scope.class_id, empty_baseline=not review.current.student_ids)
            if get_active_school_year(root) != review.scope.school_year:
                raise EnrollmentHistoryError("Active school year required.")
        except OSError as error:
            raise EnrollmentHistoryError("Cannot verify local classroom.") from error
        if _fresh(review) != HistoryInventory():
            raise EnrollmentHistoryError("Enrollment history already exists.")
        record = EnrollmentRecord(
            review.scope, 0, uuid4().hex, datetime.now(timezone.utc),
            "baseline", None, None, review.current,
        )
        try:
            write_baseline_locked(root, record)
            observed, inventory = _observe(root, review.scope.class_id, review.scope.school_year)
            if (observed.current != review.current
                    or observed.metadata_digest != review.metadata_digest
                    or inventory != HistoryInventory((record,))):
                raise EnrollmentHistoryError("Baseline observation no longer matches.")
        except Exception as error:
            raise EnrollmentCommitError(
                "Baseline publication uncertain; inspect history before retry.",
                "history_uncertain",
            ) from error
        return _receipt(record, "baseline_established")


def _require_coherent(review: EnrollmentReview, inventory: HistoryInventory) -> EnrollmentRecord:
    head = inventory.head
    if inventory.pending is not None or head is None or head.after != review.current:
        raise EnrollmentHistoryError("Enrollment history absent, stale or requires recovery.")
    return head


def _candidate_state(candidate: Roster, class_id: str) -> MembershipState:
    _require_candidate_class(candidate, class_id)
    # The canonical writer emits these same UTF-8 CSV bytes. Refuse a
    # candidate that the bounded observation path or CSV reader cannot read.
    content = _canonical_roster_bytes(candidate)
    if len(content) > _MAX_ROSTER_BYTES:
        raise EnrollmentHistoryError("Candidate roster exceeds observation size bound.")
    try:
        for _row in csv.reader(io.StringIO(content.decode("utf-8"), newline="")):
            pass
    except csv.Error as error:
        raise EnrollmentHistoryError("Candidate roster exceeds CSV reader limits.") from error
    return _membership(candidate, _roster_state_token(candidate))


def plan_enrollment_import(
    workspace_root: str | Path, class_id: str, school_year: str,
    candidate: RosterImportCandidate,
) -> EnrollmentMutationReview:
    """Opt-in full-roster preview with exact history and metadata binding."""
    review, inventory = _observe(workspace_root, class_id, school_year)
    _require_coherent(review, inventory)
    return EnrollmentMutationReview(
        review, _candidate_state(_validated_candidate(candidate), class_id),
    )


def plan_enrollment_edit(
    workspace_root: str | Path, class_id: str, school_year: str,
    change: StudentRosterChange,
) -> EnrollmentMutationReview:
    """Opt-in single-student preview, using existing stable-ID edit rules."""
    review, inventory = _observe(workspace_root, class_id, school_year)
    _require_coherent(review, inventory)
    if not isinstance(change, StudentRosterChange):
        raise EnrollmentHistoryError("Expected validated student change.")
    root, path = _validated_scope(workspace_root, class_id)
    preview, candidate = _plan(
        root, path, class_id, change,
        expected_current_state_token=review.current.roster_token,
    )
    if preview.current_state_token != review.current.roster_token:
        raise EnrollmentHistoryError("Roster changed during edit review.")
    _fresh(review)
    return EnrollmentMutationReview(review, _candidate_state(candidate, class_id))


def _commit_locked(
    review: EnrollmentMutationReview, candidate: Roster,
    *, verify_before: Callable[[], None] | None = None,
    verify_after: Callable[[], None] | None = None,
) -> EnrollmentCommitReceipt:
    baseline = review.baseline
    root = baseline.workspace_root
    class_id = baseline.scope.class_id
    inventory = _fresh(baseline)
    head = _require_coherent(baseline, inventory)
    after = _candidate_state(candidate, class_id)
    if after != review.candidate:
        raise EnrollmentHistoryError("Candidate changed after review.")
    if verify_before is not None:
        verify_before()
    if after == baseline.current:
        return _receipt(head, "no_change")
    record = EnrollmentRecord(
        baseline.scope, head.sequence + 1, uuid4().hex, datetime.now(timezone.utc),
        "transition" if after.student_ids != baseline.current.student_ids else "checkpoint",
        record_digest(head), baseline.current, after,
    )
    _, path = _validated_scope(root, class_id)
    expected = hashlib.sha256(_canonical_roster_bytes(candidate)).hexdigest()

    def check_bytes(digest: str | None) -> None:
        if _raw_digest(path) != digest:
            raise EnrollmentHistoryError("Roster bytes changed during publication.")

    check_bytes(baseline.roster_digest)
    try:
        prepare_transition_locked(root, record)
        if verify_before is not None:
            verify_before()
        observed, prepared = _observe(root, class_id, baseline.scope.school_year)
        if (observed.current != baseline.current
                or observed.metadata_digest != baseline.metadata_digest
                or observed.scope != baseline.scope
                or prepared != HistoryInventory(inventory.records, record, inventory.abandoned)):
            raise EnrollmentHistoryError("Prepared state changed before roster write.")
        check_bytes(baseline.roster_digest)
        if verify_before is not None:
            verify_before()
    except Exception as error:
        raise EnrollmentCommitError(
            "History preparation failed or is uncertain; roster writer not invoked.",
            "history_uncertain",
        ) from error
    try:
        _write_roster_unlocked(path, candidate, overwrite=bool(baseline.current.student_ids))
    except Exception as error:
        raise EnrollmentCommitError(
            "Roster write outcome uncertain; preparation retained. Do not blindly retry.",
            "roster_uncertain",
        ) from error
    try:
        if verify_after is not None:
            verify_after()
        observed, prepared = _observe(root, class_id, baseline.scope.school_year)
        if (observed.current != after
                or observed.metadata_digest != baseline.metadata_digest
                or observed.scope != baseline.scope
                or prepared != HistoryInventory(inventory.records, record, inventory.abandoned)):
            raise EnrollmentHistoryError("Post-write state does not match live operation.")
        check_bytes(expected)
        if verify_after is not None:
            verify_after()
        finalize_live_transition_locked(root, record)
        observed, finalized = _observe(root, class_id, baseline.scope.school_year)
        if (observed.current != after
                or observed.metadata_digest != baseline.metadata_digest
                or observed.scope != baseline.scope
                or finalized != HistoryInventory((*inventory.records, record), abandoned=inventory.abandoned)):
            raise EnrollmentHistoryError("Finalized state changed during verification.")
        check_bytes(expected)
    except Exception as error:
        raise EnrollmentCommitError(
            "Roster writer returned successfully; history finalization uncertain. Inspect before retry.",
            "roster_committed_history_uncertain",
        ) from error
    return _receipt(record, "committed")


def commit_enrollment_import(
    review: EnrollmentMutationReview, candidate: RosterImportCandidate, *, confirmed: bool,
) -> EnrollmentCommitReceipt:
    """Commit a reviewed full roster with history under the existing writer lock."""
    _require_confirmation(confirmed)
    baseline = review.baseline
    root, path = _validated_scope(baseline.workspace_root, baseline.scope.class_id)
    with acquire_roster_write_lock(path):
        if root != baseline.workspace_root:
            raise EnrollmentHistoryError("Workspace changed after review.")
        return _commit_locked(review, _validated_candidate(candidate))


def commit_enrollment_edit(
    review: EnrollmentMutationReview, change: StudentRosterChange, *, confirmed: bool,
) -> EnrollmentCommitReceipt:
    """Commit a reviewed exact individual edit using the existing edit planner."""
    _require_confirmation(confirmed)
    if not isinstance(change, StudentRosterChange):
        raise EnrollmentHistoryError("Expected validated student change.")
    baseline = review.baseline
    class_id = baseline.scope.class_id
    root, path = _validated_scope(baseline.workspace_root, class_id)
    with acquire_roster_write_lock(path):
        if root != baseline.workspace_root:
            raise EnrollmentHistoryError("Workspace changed after review.")
        _fresh(baseline)
        _, candidate = _plan(
            root, path, class_id, change,
            expected_current_state_token=baseline.current.roster_token,
        )
        return _commit_locked(review, candidate)


def plan_enrollment_recovery(
    workspace_root: str | Path, class_id: str, school_year: str,
) -> EnrollmentReview:
    """Observe exact recovery state without inferring a pending write succeeded."""
    review, inventory = _observe(workspace_root, class_id, school_year)
    if inventory.head is None or (inventory.pending is None and inventory.head.after == review.current):
        raise EnrollmentHistoryError("No stale history or preparation to inspect.")
    return review


def cleanup_enrollment_recovery(
    review: EnrollmentReview, *, confirmed: bool,
) -> EnrollmentCommitReceipt:
    """Only remove preparation already represented by a coherent finalized head."""
    _require_confirmation(confirmed)
    root, path = _validated_scope(review.workspace_root, review.scope.class_id)
    with acquire_roster_write_lock(path):
        inventory = _fresh(review)
        record = inventory.head
        if (record is None or not (inventory.pending_matches_finalized or inventory.pending_abandoned_by_head)
                or record.after != review.current):
            raise EnrollmentHistoryError(
                "Unresolved preparation cannot be certified or removed automatically."
            )
        try:
            if inventory.pending_abandoned_by_head:
                cleanup_abandoned_preparation_locked(root, record)
            else:
                cleanup_finalized_preparation_locked(root, record)
            observed, after = _observe(root, review.scope.class_id, review.scope.school_year)
            if (after != HistoryInventory(inventory.records, abandoned=inventory.abandoned)
                    or observed.current != review.current
                    or observed.metadata_digest != review.metadata_digest):
                raise EnrollmentHistoryError("Recovery cleanup verification failed.")
        except Exception as error:
            raise EnrollmentCommitError(
                "Recovery cleanup uncertain; inspect before retry.", "history_uncertain",
            ) from error
        return _receipt(record, "finalized_preparation_cleaned")

def commit_enrollment_rebaseline(
    review: EnrollmentReview, *, confirmed: bool,
) -> EnrollmentCommitReceipt:
    """Explicitly establish a fresh observation after a same-scope history gap.

    Prior records and any ambiguous preparation remain preserved. No enrollment
    transition or historical date is inferred from the gap.
    """
    _require_confirmation(confirmed)
    root, path = _validated_scope(review.workspace_root, review.scope.class_id)
    with acquire_roster_write_lock(path):
        inventory = _fresh(review)
        head = inventory.head
        if head is None or (inventory.pending is None and head.after == review.current):
            raise EnrollmentHistoryError("No history gap to rebaseline.")
        if inventory.pending_matches_finalized or inventory.pending_abandoned_by_head:
            raise EnrollmentHistoryError("Use exact finalized preparation cleanup first.")
        record = EnrollmentRecord(
            review.scope, head.sequence + 1, uuid4().hex, datetime.now(timezone.utc),
            "rebaseline", record_digest(head), head.after, review.current,
            review.pending_digest,
        )
        try:
            rebaseline_locked(root, record)
            observed, after = _observe(root, review.scope.class_id, review.scope.school_year)
            if (after.head != record or after.pending is not None
                    or observed.current != review.current
                    or observed.metadata_digest != review.metadata_digest
                    or observed.scope != review.scope):
                raise EnrollmentHistoryError("Recovery baseline verification failed.")
        except Exception as error:
            raise EnrollmentCommitError(
                "Recovery baseline uncertain; preserve history and inspect before retry.",
                "history_uncertain",
            ) from error
        return _receipt(record, "rebaseline_established")


MembershipStatus = Literal["current", "historically_verified", "unknown", "conflicted"]
HistoryIntegrity = Literal["not_established", "coherent", "conflicted", "unavailable"]


@dataclass(frozen=True, slots=True)
class EnrollmentMembership:
    """One exact class/year/student observation, never an as-of-date ruling.

    current_presence is independent of historical integrity; None means current
    presence could not be established. Evidence times are observation times,
    not effective dates. A gap count warns against claims of continuous coverage.
    """

    class_id: str
    school_year: str
    student_id: str
    status: MembershipStatus
    current_presence: bool | None
    history_integrity: HistoryIntegrity
    scope: EnrollmentScope | None = None
    observed_at: datetime | None = None
    evidence_digest: str | None = None
    history_head: str | None = None
    coverage_gaps: int = 0


def query_enrollment_membership(
    workspace_root: str | Path, class_id: str, school_year: str, student_id: str,
) -> EnrollmentMembership:
    """Read exact canonical membership and independently validated history.

    Invalid identifiers are request errors. Missing or wrong class/year is
    unknown, not evidence of absence. No history or roster files are created.
    Unresolved preparation, observed writer lock, invalid storage or head drift
    blocks historical certification, even when current presence is observable.
    """
    validate_identifier(class_id, "class_id")
    validate_identifier(student_id, "student_id")
    if validate_school_year(school_year) != school_year:
        raise EnrollmentHistoryError("School year must be canonical.")

    def result(
        status: MembershipStatus, presence: bool | None, integrity: HistoryIntegrity,
        scope: EnrollmentScope | None = None, evidence: EnrollmentRecord | None = None,
        head: str | None = None, gaps: int = 0,
    ) -> EnrollmentMembership:
        return EnrollmentMembership(
            class_id, school_year, student_id, status, presence, integrity, scope,
            None if evidence is None else evidence.observed_at,
            None if evidence is None else record_digest(evidence), head, gaps,
        )

    scope: EnrollmentScope | None = None
    try:
        root, path = _validated_scope(workspace_root, class_id)
        metadata_path = class_metadata_path(root, class_id)
        if not metadata_path.exists():
            return result("unknown", None, "unavailable")
        digest = _metadata_digest(metadata_path)
        metadata = load_class_metadata_for_class(root, class_id)
        if metadata.school_year != school_year:
            return result("unknown", None, "unavailable")
        scope = EnrollmentScope(class_id, school_year, metadata.created_at)
        current = _bounded_roster_state(root, class_id)
        if (_bounded_roster_state(root, class_id) != current
                or _metadata_digest(metadata_path) != digest):
            return result("conflicted", None, "conflicted", scope)
    except StudentRosterEditError as error:
        if error.reason == "missing_class":
            return result("unknown", None, "unavailable")
        return result("conflicted", None, "conflicted", scope)
    except (ValueError, OSError, RuntimeError, ClassMetadataError, RosterError):
        return result("conflicted", None, "conflicted", scope)

    presence = student_id in current.student_ids
    try:
        lock = roster_write_lock_path(path)
        try:
            lock.lstat()
        except FileNotFoundError:
            pass
        else:
            return result("conflicted", presence, "conflicted", scope)
        review, inventory = _observe(root, class_id, school_year)
        try:
            lock.lstat()
        except FileNotFoundError:
            pass
        else:
            return result("conflicted", presence, "conflicted", scope)
        if (review.current != current or review.scope != scope
                or review.metadata_digest != digest):
            return result("conflicted", None, "conflicted", scope)
        head = inventory.head
        if head is None:
            return result("current" if presence else "unknown", presence, "not_established", scope)
        if inventory.pending is not None or head.after != current:
            return result("conflicted", presence, "conflicted", scope)
        # Finalized observations remain evidence of observed membership even
        # across a reviewed gap. Never infer a removal date or continuous tenure.
        evidence = next(
            (record for record in reversed(inventory.records)
             if student_id in record.after.student_ids), None,
        )
        gaps = sum(record.kind == "rebaseline" for record in inventory.records)
        return result(
            "current" if presence else "historically_verified" if evidence is not None else "unknown",
            presence, "coherent", scope, evidence, record_digest(head), gaps,
        )
    except (ValueError, OSError, RuntimeError, ClassMetadataError, RosterError, StudentRosterEditError):
        return result("conflicted", presence, "conflicted", scope)
