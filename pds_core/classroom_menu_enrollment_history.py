"""Reviewed teacher-facing enrollment history establishment and recovery."""
from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from pds_core.classroom_menu_scope import scope_refusal
from pds_core._enrollment_history_storage import history_path_present
from pds_core.classroom_menu_roster_import import _ImportFlow, _Back, _Refusal, _Return, _context
from pds_core.classroom_menu_school_year import _header
from pds_core.classroom_school_year_commit import _local_year_lock, SchoolYearCommitError
from pds_core.enrollment_history import (
    EnrollmentCommitError,
    EnrollmentReview,
    _observe,
    cleanup_enrollment_recovery,
    _establish_in_locked_year,
    commit_enrollment_rebaseline,
    plan_enrollment_baseline,
    plan_enrollment_recovery,
)
from pds_core.class_metadata import ClassMetadataError
from pds_core.classroom_discovery import ClassroomDiscoveryError
from pds_core.classroom_admin_preview import ClassroomAdministrationPreviewError
from pds_core.roster_edits import StudentRosterEditError
from pds_core.rosters import RosterError
from pds_core.teacher_context import (
    SharedTeacherMenuRequest, SharedTeacherMenuResult, TeacherDurability, TeacherMenuExit,
)


class _HistoryFlow(_ImportFlow):
    def show_review(self, review: EnrollmentReview, *, recovery: bool) -> None:
        _header(self.request, "Review enrollment observation", self.output)
        print(f"Workspace: {json.dumps(str(review.workspace_root))}", file=self.output)
        print(f"Class: {review.scope.class_id}; school year: {review.scope.school_year}", file=self.output)
        print(f"Class created: {review.scope.class_created_at.isoformat()}", file=self.output)
        print(f"Roster witness: {review.current.roster_token}", file=self.output)
        print(f"History head: {review.history_head or 'none'}", file=self.output)
        print(f"Pending intent: {review.pending_digest or 'none'}", file=self.output)
        ids = review.current.student_ids
        print(f"Currently observed IDs: {len(ids)}", file=self.output)
        if sum(len(item) for item in ids) > 160_000 or any(len(item) > 1000 for item in ids):
            raise _Refusal("Exact membership review exceeds interactive limits.")
        for offset in range(0, len(ids), 12):
            if offset and offset % 96 == 0:
                if self.read("N. Next review page  B/M/Q: ").casefold() != "n":
                    raise _Back
            print(json.dumps(ids[offset:offset + 12], ensure_ascii=True), file=self.output)
        if recovery:
            print("Prior evidence is retained. A fresh baseline does not certify any ambiguous change.", file=self.output)
        print("Observation starts now; no earlier membership dates are inferred.", file=self.output)
        print("Close other classroom writers and ensure the roster and class year are correct.", file=self.output)
        print("PREVIEW ONLY — no write occurred.", file=self.output)

    def run(self) -> SharedTeacherMenuResult | None:
        try:
            context = _context(self.root, self.class_id, self.year)
            assert self.year is not None
            if not history_path_present(self.root, self.class_id):
                review = plan_enrollment_baseline(self.root, self.class_id, self.year)
                self.show_review(review, recovery=False)
                operation = "establish"
            else:
                observed, inventory = _observe(self.root, self.class_id, self.year)
                if inventory.head is None and inventory.pending is None:
                    review = plan_enrollment_baseline(self.root, self.class_id, self.year)
                    self.show_review(review, recovery=False)
                    operation = "establish"
                elif inventory.pending is None and inventory.head is not None and inventory.head.after == observed.current:
                    _header(self.request, "Verified enrollment history", self.output)
                    print(f"Class: {self.class_id}; school year: {self.year}", file=self.output)
                    print(f"Finalized observations: {len(inventory.records)}", file=self.output)
                    print("History matches the observed canonical roster. Core classroom edits will maintain it.", file=self.output)
                    print("External and legacy roster writers do not certify history.", file=self.output)
                    self.read("B. Back  M. Main Menu  Q. Quit: ")
                    return None
                else:
                    review = plan_enrollment_recovery(self.root, self.class_id, self.year)
                    self.show_review(review, recovery=True)
                    operation = ("cleanup" if inventory.pending_matches_finalized or inventory.pending_abandoned_by_head
                                 else "rebaseline")
                    print(f"Proposed operation: {operation}", file=self.output)
            if operation == "establish":
                if self.request.caller_application != "PDS Core":
                    raise _Refusal("Establish history only in standalone Core.")
                if self.read(
                    "Verify local non-synced storage, exclusive Core administration, "
                    "no older or external writers and a restorable backup. "
                    "Type LOCAL ONLY to proceed: "
                ).strip() != "LOCAL ONLY":
                    raise _Back
            if self.read("C. Confirm reviewed observation or recovery  B/M/Q: ").casefold() != "c":
                raise _Back
            refusal = scope_refusal(self.request, self.root, self.year, self.errors)
            if refusal is not None:
                return refusal
            with _local_year_lock(self.root):
                if _context(self.root, self.class_id, self.year) != context:
                    raise _Refusal("Class or school year changed; review again.")
                if operation == "establish":
                    _establish_in_locked_year(review)
                elif operation == "cleanup":
                    cleanup_enrollment_recovery(review, confirmed=True)
                else:
                    commit_enrollment_rebaseline(review, confirmed=True)
            return self.receipt(
                TeacherMenuExit.BACK, "Enrollment history operation committed.",
                TeacherDurability.COMMITTED,
            )
        except _Back:
            return None
        except _Return as nav:
            return self.receipt(nav.outcome, "Enrollment history review returned.")
        except EnrollmentCommitError as error:
            return self.history_failure(error)
        except _Refusal as error:
            print(str(error), file=self.errors)
        except (ValueError, OSError, RuntimeError, RosterError, ClassMetadataError,
                StudentRosterEditError, SchoolYearCommitError, ClassroomDiscoveryError,
                ClassroomAdministrationPreviewError):
            print("Enrollment history unavailable or conflicted; preserve records and inspect before retry.", file=self.errors)
        return self.receipt(TeacherMenuExit.FAILED, "Enrollment history operation refused.")


def run_enrollment_history_review(
    request: SharedTeacherMenuRequest, *, workspace_root: Path, class_id: str,
    expected_active_year: str | None, read_line: Callable[[], str],
    output: TextIO, error_output: TextIO,
) -> SharedTeacherMenuResult | None:
    return _HistoryFlow(
        request, workspace_root, class_id, expected_active_year,
        read_line, output, error_output,
    ).run()
