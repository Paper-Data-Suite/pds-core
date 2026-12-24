"""One-session roster review. Keep teacher details out of the JSON receipt."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TextIO

from pds_core.cli_support.roster_edits import (
    EXIT_STALE, EXIT_UNCERTAIN, MAX_CHANGE_FILE_BYTES, _read_change_file,
)
from pds_core.cli_support.roster_imports import _emit_json
from pds_core.enrollment_history import EnrollmentCommitError, _MAX_ROSTER_BYTES
from pds_core.reviewed_roster import (
    RosterReviewError, commit_reviewed_roster, plan_reviewed_roster, review_source,
)
from pds_core.roster_edits import StudentRosterChange, StudentRosterEditError
from pds_core.rosters import Roster, RosterError, load_roster
from pds_core.routes import class_roster_path
from pds_core.standards import StandardsLibrary


def _display(roster: Roster, output: TextIO) -> None:
    print(json.dumps(roster.columns), file=output)
    for student in roster.students:
        row = dict(student.extra_fields)
        row.update(class_id=roster.class_id, student_id=student.student_id,
                   first_name=student.first_name, last_name=student.last_name,
                   period=student.period)
        print(json.dumps([row[column] for column in roster.columns]), file=output)


def handle_review(
    args: argparse.Namespace, library: StandardsLibrary, stdout: TextIO, stderr: TextIO,
) -> int:
    root = Path(args.workspace or ".")
    path: Path = args.candidate_csv or args.change_file
    limit = _MAX_ROSTER_BYTES if args.candidate_csv else MAX_CHANGE_FILE_BYTES
    command = "roster review"

    def failure(reason: str, message: str, status: int) -> int:
        code = f"roster_review.{reason}"
        if args.format == "json":
            _emit_json(command, root, False, {}, stdout, error_code=code, error_message=message)
        else:
            print(f"Error [{code}]: {message}", file=stderr)
        return status

    def read() -> Roster | StudentRosterChange:
        source.verify()
        proposal = load_roster(path) if args.candidate_csv else _read_change_file(str(path))
        source.verify()
        return proposal

    try:
        if not root.is_absolute():
            raise RosterReviewError("scope", "Supply an absolute --workspace.")
        if path == class_roster_path(root, args.class_id):
            raise RosterReviewError("scope", "Choose an external input.")
        source = review_source(path, limit)
        proposal = read()
        review = plan_reviewed_roster(root, args.class_id, args.year, proposal)
        if not set(review.current.columns) <= set(review.preview.candidate.columns):
            raise RosterReviewError("unsupported", "Retain existing optional columns.")
        print(f"Workspace {json.dumps(str(root))}, class {args.class_id}, year {args.year}",
              file=stderr)
        print(f"Input {json.dumps(str(path))}. History tracked: "
              f"{review.baseline.history_head is not None}", file=stderr)
        print("Before", file=stderr)
        _display(review.current, stderr)
        print("After", file=stderr)
        _display(review.preview.candidate, stderr)
        print(f"Would write: {review.would_write}. Columns changed: {review.columns_changed}. "
              f"Row order changed: {review.row_order_changed}.", file=stderr)
        print("Type CONFIRM to apply this exact review: ", end="", file=stderr, flush=True)
        try:
            confirmed = sys.stdin.readline().strip() == "CONFIRM"
        except (KeyboardInterrupt, EOFError):
            confirmed = False
        result = commit_reviewed_roster(
            review, root, args.class_id, args.year, read() if confirmed else proposal,
            confirmed=confirmed, source=source,
        )
    except EnrollmentCommitError as error:
        return failure(error.outcome, "Preserve roster and history. Inspect before retry.", EXIT_UNCERTAIN)
    except RosterReviewError as error:
        return failure(error.reason, str(error), EXIT_STALE)
    except (OSError, ValueError, RosterError, StudentRosterEditError):
        return failure("invalid_input", "Check the local source and class.", 2)
    if args.format == "json":
        _emit_json(command, root, True, {"outcome": result.outcome}, stdout)
    else:
        print(result.outcome, file=stdout)
    return 0
