"""Opt-in, local, existing-class roster changes. No paired publication."""
from __future__ import annotations

import hashlib
import os
import re
import stat
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from pds_core._enrollment_history import EnrollmentHistoryError
from pds_core._enrollment_history_storage import (
    _entries, _HISTORY_DIRECTORY, require_history_absent_locked,
)
from pds_core._roster_write_lock import (
    RosterWriteLockError, acquire_roster_write_lock,
)
from pds_core.classroom_admin_preview import ClassroomAdministrationPreviewError
from pds_core.classroom_school_year_commit import SchoolYearCommitError, _local_year_lock
from pds_core.enrollment_history import (
    EnrollmentCommitError, EnrollmentMutationReview, EnrollmentReview,
    _MAX_ROSTER_BYTES, _candidate_state, _commit_locked, _observe,
)
from pds_core.identifiers import validate_identifier
from pds_core.roster_edits import StudentRosterChange, StudentRosterEditError, _plan
from pds_core.roster_imports import (
    RosterImportPreview, _canonical_roster_bytes, _load_current_state,
    _validated_candidate, plan_roster_import,
)
from pds_core.rosters import Roster, RosterError, _write_roster_unlocked
from pds_core.routes import class_roster_path
from pds_core.school_years import get_active_school_year, validate_school_year
from pds_core.workspace import WorkspaceRootError

REVIEWED_ROSTER_VERSION = 1
_Identity = tuple[int, int]
_Proposal = Roster | StudentRosterChange


class RosterReviewError(EnrollmentHistoryError):
    """Pre-publication refusal. Never fall back to an unreviewed writer."""

    def __init__(self, reason: str, message: str) -> None:
        self.reason = reason
        super().__init__(message)


@dataclass(frozen=True, slots=True)
class _Witness:
    workspace: _Identity
    folder: _Identity
    metadata: _Identity
    metadata_digest: str
    ledger: _Identity | None
    year_digest: str
    roster_digest: str


@dataclass(frozen=True, slots=True)
class RosterReview:
    baseline: EnrollmentReview
    preview: RosterImportPreview
    change: StudentRosterChange | None
    witness: _Witness
    current: Roster

    @property
    def would_write(self) -> bool:
        """Row deltas alone omit row and column reordering."""
        return self.preview.current_state_token != self.preview.candidate_state_token

    @property
    def columns_changed(self) -> bool:
        return self.current.columns != self.preview.candidate.columns

    @property
    def row_order_changed(self) -> bool:
        """Compare the relative order of retained students, excluding adds/drops."""
        before = [row.student_id for row in self.current.students]
        after = [row.student_id for row in self.preview.candidate.students]
        shared = set(before).intersection(after)
        return [s for s in before if s in shared] != [s for s in after if s in shared]


@dataclass(frozen=True, slots=True)
class RosterReceipt:
    outcome: Literal["committed", "no_change", "cancelled"]
    history_head: str | None


def _attributes(path: Path) -> int:
    # Windows lstat can follow non-name-surrogate reparse points.
    if os.name == "nt":
        import ctypes

        attributes = ctypes.windll.kernel32.GetFileAttributesW(ctypes.c_wchar_p(str(path)))
        if attributes == -1:
            raise ctypes.WinError()
        return int(attributes)
    return 0


def _identity(path: Path, *, directory: bool = False) -> _Identity:
    attributes = _attributes(path)
    # REPARSE_POINT, OFFLINE, RECALL_ON_OPEN, RECALL_ON_DATA_ACCESS
    unsupported = 0x400 | 0x1000 | 0x40000 | 0x400000
    if attributes & unsupported:
        raise RosterReviewError("custody", "Use a regular local, non-synced class.")
    info = path.lstat()
    check = stat.S_ISDIR if directory else stat.S_ISREG
    if (not check(info.st_mode) or not info.st_ino
            or (not directory and info.st_nlink != 1)
            or getattr(info, "st_file_attributes", 0) & unsupported):
        raise RosterReviewError("custody", "Class path identity cannot be verified.")
    return info.st_dev, info.st_ino


def _digest(path: Path, limit: int) -> str:
    _identity(path)
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise RosterReviewError("unsupported", "File exceeds the review limit.")
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True, slots=True)
class ReviewedSource:
    path: Path
    limit: int
    identity: _Identity
    digest: str

    def verify(self) -> None:
        if review_source(self.path, self.limit) != self:
            raise RosterReviewError("stale", "Candidate changed; review again.")


def review_source(path: Path, limit: int) -> ReviewedSource:
    """Check the original path before opening a bounded external input."""
    if (not path.is_absolute() or ".." in path.parts
            or path.drive.startswith("\\\\") or ":" in str(path)[len(path.drive):]):
        raise RosterReviewError("custody", "Select an absolute local input file.")
    try:
        for parent in reversed(path.parents):
            _identity(parent, directory=True)
        return ReviewedSource(path, limit, _identity(path), _digest(path, limit))
    except OSError as error:
        raise RosterReviewError("unavailable", "Cannot verify input. Review again.") from error


def _inspect(root: Path, class_id: str, *, empty_baseline: bool = False) -> _Witness:
    if re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])", class_id):
        raise RosterReviewError("scope", "Class identifier is reserved.")
    if (not root.is_absolute() or ".." in root.parts or root == root.parent
            or "%" in str(root) or "$" in str(root)
            or root.drive.startswith("\\\\")):
        raise RosterReviewError("custody", "Select an absolute local workspace.")
    for parent in reversed(root.parents):
        _identity(parent, directory=True)
    workspace = _identity(root, directory=True)
    path = class_roster_path(root, class_id)
    _identity(path.parent.parent, directory=True)
    folder = _identity(path.parent, directory=True)
    _identity(root / "settings", directory=True)
    metadata = _identity(path.parent / "class.json")
    ledger = path.parent / _HISTORY_DIRECTORY
    try:
        history = _identity(ledger, directory=True)
    except FileNotFoundError:
        history = None
    else:
        for name in _entries(ledger):
            _identity(ledger / name)
    return _Witness(
        workspace, folder, metadata, _digest(path.parent / "class.json", 65536), history,
        _digest(root / "settings" / "school_year.json", 65536),
        '' if empty_baseline else _digest(path, _MAX_ROSTER_BYTES),
    )


def _review(root: Path, class_id: str, year: str, proposal: _Proposal) -> RosterReview:
    validate_identifier(class_id, "class_id")
    validate_school_year(year)
    witness = _inspect(root, class_id)
    if str(root.resolve(strict=True)) != str(root) or get_active_school_year(root) != year:
        raise RosterReviewError("scope", "Select the canonical workspace and active year.")
    baseline, inventory = _observe(root, class_id, year)
    if witness.metadata_digest != baseline.metadata_digest:
        raise RosterReviewError("stale", "Metadata changed. Review again.")
    if witness.ledger is not None:
        if inventory.pending is not None:
            raise RosterReviewError("pending", "Inspect pending enrollment recovery.")
        if inventory.head is None or inventory.head.after != baseline.current:
            raise RosterReviewError("conflict", "Reconcile enrollment history and roster.")
    elif inventory.head is not None or inventory.pending is not None:
        raise RosterReviewError("stale", "History changed during review.")
    change = None
    if isinstance(proposal, StudentRosterChange):
        change = proposal
        _, roster = _plan(
            root, class_roster_path(root, class_id), class_id, change,
            expected_current_state_token=baseline.current.roster_token,
        )
    elif isinstance(proposal, Roster):
        roster = _validated_candidate(proposal)
    else:
        raise RosterReviewError("unsupported", "Supply a roster snapshot or a student edit.")
    candidate = _candidate_state(roster, class_id)
    if roster.columns[0].startswith("\ufeff"):
        # The utf-8-sig reader would silently remove this header character.
        raise RosterReviewError("unsupported", "First column begins with a byte order mark.")
    current, token = _load_current_state(root, class_id)
    if current is None or token != baseline.current.roster_token:
        raise RosterReviewError("stale", "Roster changed. Review again.")
    preview = plan_roster_import(root, class_id, roster)
    if preview.additions and preview.removals:
        raise RosterReviewError(
            "identity", "Resolve additions and removals separately. Do not infer ID corrections.",
        )
    if (preview.current_state_token != baseline.current.roster_token
            or preview.candidate_state_token != candidate.roster_token
            or _inspect(root, class_id) != witness
            or _observe(root, class_id, year)[0] != baseline):
        raise RosterReviewError("stale", "Class changed. Review again.")
    return RosterReview(baseline, preview, change, witness, current)


def plan_reviewed_roster(
    workspace_root: str | Path, class_id: str, school_year: str, proposal: _Proposal,
) -> RosterReview:
    """Compare an in-memory proposal with an existing active-year roster."""
    try:
        return _review(Path(workspace_root), class_id, school_year, proposal)
    except RosterReviewError:
        raise
    except (OSError, ValueError, RosterError, StudentRosterEditError, RuntimeError,
            WorkspaceRootError) as error:
        raise RosterReviewError(
            "unavailable", "Inspect class, roster and enrollment history before continuing."
        ) from error


def _publish(review: RosterReview, path: Path, source: ReviewedSource | None) -> RosterReceipt:
    baseline = review.baseline
    root, scope = baseline.workspace_root, baseline.scope
    roster = review.preview.candidate
    after = _candidate_state(roster, scope.class_id)
    expected = hashlib.sha256(_canonical_roster_bytes(roster)).hexdigest()

    def verify_before() -> None:
        if source is not None:
            source.verify()
        if _inspect(root, scope.class_id) != review.witness:
            raise RosterReviewError("stale", "Class files changed. Review again.")

    def verify_after() -> None:
        if _inspect(root, scope.class_id) != replace(review.witness, roster_digest=expected):
            raise EnrollmentHistoryError("Unexpected roster publication.")

    verify_before()
    if baseline.history_head is not None:
        result = _commit_locked(
            EnrollmentMutationReview(baseline, after), roster,
            verify_before=verify_before, verify_after=verify_after,
        )
        if result.outcome == "no_change":
            return RosterReceipt("no_change", result.history_head)
        try:
            verify_after()
        except Exception as error:
            raise EnrollmentCommitError(
                "Roster was saved. Inspect class and history before continuing.",
                "roster_committed_history_uncertain",
            ) from error
        return RosterReceipt("committed", result.history_head)
    require_history_absent_locked(root, scope.class_id)
    verify_before()
    if after == baseline.current:
        return RosterReceipt("no_change", None)
    try:
        _write_roster_unlocked(path, roster, overwrite=True)
        verify_after()
        current, _ = _observe(root, scope.class_id, scope.school_year)
        if current != replace(baseline, current=after, roster_digest=expected):
            raise EnrollmentHistoryError("Unexpected roster publication.")
        verify_after()
    except Exception as error:
        raise EnrollmentCommitError(
            "Inspect the saved roster before retrying.", "roster_uncertain",
        ) from error
    return RosterReceipt("committed", None)


def commit_reviewed_roster(
    review: RosterReview, workspace_root: str | Path, class_id: str, school_year: str,
    proposal: _Proposal, *, confirmed: bool, source: ReviewedSource | None = None,
) -> RosterReceipt:
    """Confirm the original target and proposal under year then roster coordination."""
    baseline = review.baseline
    if confirmed is False:
        return RosterReceipt("cancelled", baseline.history_head)
    root = Path(workspace_root)
    if (confirmed is not True or str(root) != str(baseline.workspace_root)
            or class_id != baseline.scope.class_id or school_year != baseline.scope.school_year):
        raise RosterReviewError("scope", "Confirm the exact class and year again.")
    path = class_roster_path(root, class_id)
    try:
        if _inspect(root, class_id) != review.witness:
            raise RosterReviewError("stale", "Class files changed. Review again.")
        with _local_year_lock(root):
            if _inspect(root, class_id) != review.witness:
                raise RosterReviewError("stale", "Class changed during lock acquisition.")
            with acquire_roster_write_lock(path):
                fresh = _review(root, class_id, school_year, proposal)
                if fresh != review:
                    raise RosterReviewError("stale", "Class or proposal changed. Review again.")
                return _publish(fresh, path, source)
    except (EnrollmentCommitError, RosterReviewError):
        raise
    except (SchoolYearCommitError, RosterWriteLockError, ClassroomAdministrationPreviewError) as error:
        raise RosterReviewError("busy", "Local writer lock unavailable. Review again.") from error
    except (OSError, ValueError, RosterError, StudentRosterEditError, RuntimeError,
            WorkspaceRootError) as error:
        raise RosterReviewError("unavailable", "Inspect class and history before retry.") from error
