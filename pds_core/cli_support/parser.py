"""Parser construction for the pds-core CLI."""

from __future__ import annotations

import argparse
from datetime import date, datetime
from pathlib import Path
import re
from typing import Any

from pds_core.cli_support.reviewed_roster import handle_review

from pds_core.academic_periods import (
    ACADEMIC_PERIOD_LIFECYCLES,
    ACADEMIC_PERIOD_TYPES,
)
from pds_core.academic_work_registrations import (
    ACADEMIC_WORK_INTENTS,
    ACADEMIC_WORK_REGISTRATION_LIFECYCLES,
)
from pds_core.cli_support.academic_periods import (
    handle_periods_list,
    handle_periods_validate,
)
from pds_core.cli_support.academic_registry import (
    handle_registry_clear_lock,
    handle_registry_list,
    handle_registry_rebuild,
    handle_registry_show,
    handle_registry_status,
    handle_registry_validate,
)
from pds_core.cli_support.context import ArgumentParser
from pds_core.cli_support.notes import add_notes_parser
from pds_core.cli_support.roster_imports import (
    handle_roster_import_commit,
    handle_roster_import_preview,
)
from pds_core.cli_support.roster_edits import (
    handle_student_roster_commit,
    handle_student_roster_preview,
)
from pds_core.cli_support.menu import handle_standards_menu
from pds_core.cli_support.profiles import (
    add_profile_metadata_arguments,
    add_profile_standard_arguments,
    handle_profile_add_standard,
    handle_profile_add_standards,
    handle_profile_create,
    handle_profile_export,
    handle_profile_import,
    handle_profile_remove_standard,
    handle_profile_remove_standards,
    handle_profile_replace,
    handle_profile_show,
    handle_profile_set_standards,
    handle_profile_validate,
)
from pds_core.cli_support.standards_io import (
    handle_standards_export,
    handle_standards_import,
    handle_standards_validate,
    handle_standards_validate_file,
)
from pds_core.cli_support.standards_mutation import (
    add_standard_mutation_fields,
    handle_standards_add,
    handle_standards_add_batch,
    handle_standards_reactivate,
    handle_standards_replace,
    handle_standards_retire,
    handle_standards_upsert,
)
from pds_core.cli_support.standards_read import (
    add_profile_filters,
    add_standard_filters,
    handle_standards_categories,
    handle_standards_domains,
    handle_standards_list,
    handle_standards_profiles,
    handle_standards_search,
    handle_standards_show,
    handle_standards_sources,
    handle_standards_subjects,
)
from pds_core.cli_support.starter_standards import (
    handle_starter_standards_install,
    handle_starter_standards_list,
    handle_starter_standards_preview,
    handle_starter_standards_validate,
)
from pds_core.cli_support.class_commands import handle_class_creation
from pds_core.classroom_entry import handle_classroom_menu
from pds_core.cli_support.classroom_standards_commands import handle_guarded_standards
from pds_core.cli_support.school_year_commands import (
    handle_year_commit,
    handle_year_preview,
)
from pds_core.cli_support.workspace_management import (
    handle_workspace_paths,
    handle_workspace_reset,
    handle_workspace_set,
    handle_workspace_show,
    handle_workspace_validate,
)
from pds_core.cli_support.workspace_preference_commands import (
    handle_workspace_preference_commit,
    handle_workspace_preference_preview,
)
from pds_core.identifiers import IdentifierValidationError, validate_identifier
from pds_core.publication_records import PUBLICATION_CAPABILITIES
from pds_core.school_years import SchoolYearValidationError, validate_school_year


def build_parser() -> argparse.ArgumentParser:
    parser = ArgumentParser(
        prog="pds-core",
        description=(
            "Paper Data Suite core utilities. Standards commands load the "
            "active workspace standards library unless --workspace is supplied; "
            "a missing standards/library.json is treated as an empty library. "
            "For standards commands, standard_id and profile_id are durable "
            "internal IDs; code, title, and source are display fields."
        ),
    )
    parser.add_argument(
        "--workspace",
        metavar="PATH",
        help=(
            "Use this Paper Data Suite workspace root for this "
            "command without saving configuration."
        ),
    )

    subparsers = parser.add_subparsers(dest="command")
    standards = subparsers.add_parser(
        "standards",
        description=(
            "Browse, validate, import, export, and mutate the standards "
            "library. standard_id is the durable Paper Data Suite identifier; "
            "code is a teacher-facing display code and may not be unique. "
            "Retire/reactivate are non-destructive; destructive standard "
            "deletion is not supported."
        ),
        help="Browse, validate, import, export, and mutate the standards library.",
    )
    standards_subparsers = standards.add_subparsers(dest="standards_command")

    _add_workspace_parser(subparsers)
    add_notes_parser(subparsers)
    _add_roster_parser(subparsers)
    _add_academic_parser(subparsers)
    _add_validate_parser(standards_subparsers)
    _add_validate_file_parser(standards_subparsers)
    _add_menu_parser(standards_subparsers)
    _add_import_parser(standards_subparsers)
    _add_export_parser(standards_subparsers)
    _add_starter_parser(standards_subparsers)
    _add_list_parser(standards_subparsers)
    _add_show_parser(standards_subparsers)
    _add_standard_mutation_parsers(standards_subparsers)
    _add_search_parser(standards_subparsers)
    _add_browse_value_parsers(standards_subparsers)
    _add_profiles_parser(standards_subparsers)
    _add_profile_parser(standards_subparsers)

    return parser


def _positive(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("value must be a positive integer")
    return parsed


def _nonnegative(value: str) -> int:
    parsed = int(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("value must be a nonnegative integer")
    return parsed


def _aware_datetime(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("value must be an ISO 8601 datetime") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise argparse.ArgumentTypeError("datetime must include a UTC offset")
    return parsed


def _calendar_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("value must be an ISO date (YYYY-MM-DD)") from error


def _identifier(value: str) -> str:
    try:
        return validate_identifier(value, "identifier")
    except IdentifierValidationError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def _module_identifier(value: str) -> str:
    result = _identifier(value)
    if result != result.lower():
        raise argparse.ArgumentTypeError("module ID must be lowercase")
    return result


def _school_year(value: str) -> str:
    try:
        return validate_school_year(value)
    except SchoolYearValidationError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def _publication_id(value: str) -> str:
    if re.fullmatch(r"pub_[0-9a-f]{32}", value) is None:
        raise argparse.ArgumentTypeError("publication ID must use pub_<32 lowercase hex characters>")
    return value


def _sha256(value: str) -> str:
    if re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise argparse.ArgumentTypeError("SHA-256 must be 64 lowercase hexadecimal characters")
    return value


def _format(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--format", choices=("text", "json"), default="text")


def _work_filters(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--class-id", type=_identifier)
    parser.add_argument("--module-id", type=_module_identifier)
    parser.add_argument("--work-id", type=_identifier)


def _page(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--limit", type=_positive)
    parser.add_argument("--offset", type=_nonnegative, default=0)


def _add_roster_parser(subparsers: argparse._SubParsersAction[Any]) -> None:
    roster = subparsers.add_parser(
        "roster",
        help="Guarded full-roster imports and individual-student edits.",
        description=(
            "Use review for an existing active class with or without history. "
            "For legacy roster-only workflows full imports use import-preview "
            "and import-commit; individual edits use student-preview and "
            "student-commit. Commit requires both reviewed state tokens."
        ),
    )
    roster_subparsers = roster.add_subparsers(dest="roster_command")
    review = roster_subparsers.add_parser(
        "review", help="Review and confirm an existing active roster in this session.",
    )
    review.add_argument("class_id", type=_identifier)
    review.add_argument("--year", required=True)
    source = review.add_mutually_exclusive_group(required=True)
    source.add_argument("--candidate-csv", type=Path)
    source.add_argument("--change-file", type=Path)
    _format(review)
    review.set_defaults(handler=handle_review)

    preview = roster_subparsers.add_parser(
        "import-preview",
        help="Validate and preview a complete roster import without writing state.",
    )
    preview.add_argument("class_id", type=_identifier)
    preview.add_argument("candidate_csv")
    _format(preview)
    preview.set_defaults(
        handler=handle_roster_import_preview,
        load_workspace_library=False,
    )

    commit = roster_subparsers.add_parser(
        "import-commit",
        help="Commit exactly one previously reviewed complete roster import.",
    )
    commit.add_argument("class_id", type=_identifier)
    commit.add_argument("candidate_csv")
    commit.add_argument(
        "--expected-current-state-token",
        required=True,
        help="Opaque current_state_token returned by import-preview.",
    )
    commit.add_argument(
        "--expected-candidate-state-token",
        required=True,
        help="Opaque candidate_state_token returned by import-preview.",
    )
    _format(commit)
    commit.set_defaults(
        handler=handle_roster_import_commit,
        load_workspace_library=False,
    )

    student_preview = roster_subparsers.add_parser(
        "student-preview",
        help="Read-only preview of one student's roster add/update/remove.",
    )
    student_preview.add_argument("class_id", type=_identifier)
    student_preview.add_argument(
        "--change-file",
        required=True,
        metavar="FILE",
        help="Bounded versioned JSON change; use - for redirected stdin.",
    )
    _format(student_preview)
    student_preview.set_defaults(
        handler=handle_student_roster_preview,
        load_workspace_library=False,
    )

    student_commit = roster_subparsers.add_parser(
        "student-commit",
        help="Commit a reviewed single-student roster change.",
    )
    student_commit.add_argument("class_id", type=_identifier)
    student_commit.add_argument(
        "--change-file",
        required=True,
        metavar="FILE",
        help="The same reviewed JSON change; use - for redirected stdin.",
    )
    student_commit.add_argument(
        "--expected-current-state-token",
        required=True,
        metavar="TOKEN",
    )
    student_commit.add_argument(
        "--expected-candidate-state-token",
        required=True,
        metavar="TOKEN",
    )
    student_commit.add_argument(
        "--confirm",
        action="store_true",
        required=True,
        help="Explicitly authorize the exact reviewed change.",
    )
    _format(student_commit)
    student_commit.set_defaults(
        handler=handle_student_roster_commit,
        load_workspace_library=False,
    )


def _add_academic_parser(subparsers: argparse._SubParsersAction[Any]) -> None:
    academic = subparsers.add_parser(
        "academic", help="Inspect and maintain typed academic registry infrastructure."
    )
    academic_subparsers = academic.add_subparsers(dest="academic_command")
    registry = academic_subparsers.add_parser(
        "registry", help="Inspect, validate, and safely maintain the academic registry."
    )
    registry_subparsers = registry.add_subparsers(dest="registry_command")

    status = registry_subparsers.add_parser("status", help="Show concise registry health and catalog readiness.")
    status.add_argument("--verify-manifests", action="store_true")
    status.add_argument("--strict", action="store_true")
    _format(status)
    status.set_defaults(handler=handle_registry_status, load_workspace_library=False)

    validate = registry_subparsers.add_parser("validate", help="Run a bounded, read-only registry audit.")
    validate.add_argument("--scope", action="append", choices=("academic-periods", "registrations", "publications", "manifests", "contracts", "catalog", "locks"), default=[])
    validate.add_argument("--school-year", type=_school_year)
    _work_filters(validate)
    validate.add_argument("--publication-id", type=_publication_id)
    validate.add_argument("--require-catalog", action="store_true")
    validate.add_argument("--require-producer-profiles", action="store_true")
    validate.add_argument("--no-installed-producer-profiles", action="store_true")
    validate.add_argument("--strict", action="store_true")
    _format(validate)
    validate.set_defaults(handler=handle_registry_validate, load_workspace_library=False)

    listing = registry_subparsers.add_parser("list", help="List canonical registry entities.")
    list_subparsers = listing.add_subparsers(dest="entity", required=True)
    registrations = list_subparsers.add_parser("registrations")
    registrations.add_argument("--school-year", type=_school_year)
    _work_filters(registrations)
    registrations.add_argument("--producer-contract-version", type=_identifier)
    registrations.add_argument("--academic-intent", choices=tuple(sorted(ACADEMIC_WORK_INTENTS)))
    registrations.add_argument("--lifecycle", choices=tuple(sorted(ACADEMIC_WORK_REGISTRATION_LIFECYCLES)))
    registrations.add_argument("--all-revisions", action="store_true")
    _page(registrations)
    _format(registrations)
    registrations.set_defaults(handler=handle_registry_list, load_workspace_library=False)

    publications = list_subparsers.add_parser("publications")
    publications.add_argument("--school-year", type=_school_year)
    _work_filters(publications)
    publications.add_argument("--publication-kind", choices=("academic_result_set", "intervention_record_set", "academic_evidence_set"))
    publications.add_argument("--capability", choices=tuple(sorted(PUBLICATION_CAPABILITIES)))
    publications.add_argument("--manifest-contract-version", type=_identifier)
    publications.add_argument("--source-contract-version", type=_identifier)
    publications.add_argument("--record-set-id", type=_identifier)
    publications.add_argument("--state", choices=("current", "series-heads", "historical", "withdrawn", "all"), default="all")
    publications.add_argument("--published-at-or-after", type=_aware_datetime)
    publications.add_argument("--published-before", type=_aware_datetime)
    _page(publications)
    _format(publications)
    publications.set_defaults(handler=handle_registry_list, load_workspace_library=False)

    withdrawals = list_subparsers.add_parser("withdrawals")
    withdrawals.add_argument("--school-year", type=_school_year)
    _work_filters(withdrawals)
    withdrawals.add_argument("--publication-kind", choices=("academic_result_set", "intervention_record_set", "academic_evidence_set"))
    withdrawals.add_argument("--published-at-or-after", type=_aware_datetime)
    withdrawals.add_argument("--published-before", type=_aware_datetime)
    _page(withdrawals)
    _format(withdrawals)
    withdrawals.set_defaults(handler=handle_registry_list, load_workspace_library=False)

    locks = list_subparsers.add_parser("locks")
    _format(locks)
    locks.set_defaults(handler=handle_registry_list, load_workspace_library=False)

    show = registry_subparsers.add_parser("show", help="Show one exact registry entity.")
    show_subparsers = show.add_subparsers(dest="entity", required=True)
    registration = show_subparsers.add_parser("registration")
    registration.add_argument("module_id", type=_module_identifier)
    registration.add_argument("class_id", type=_identifier)
    registration.add_argument("work_id", type=_identifier)
    registration.add_argument("--revision", type=_positive)
    _format(registration)
    registration.set_defaults(handler=handle_registry_show, load_workspace_library=False)
    publication = show_subparsers.add_parser("publication")
    publication.add_argument("publication_id", type=_publication_id)
    publication.add_argument("--verify-manifest", action="store_true")
    _format(publication)
    publication.set_defaults(handler=handle_registry_show, load_workspace_library=False)
    withdrawal = show_subparsers.add_parser("withdrawal")
    withdrawal.add_argument("publication_id", type=_publication_id)
    _format(withdrawal)
    withdrawal.set_defaults(handler=handle_registry_show, load_workspace_library=False)
    catalog = show_subparsers.add_parser("catalog")
    catalog.add_argument("--sources", action="store_true")
    _format(catalog)
    catalog.set_defaults(handler=handle_registry_show, load_workspace_library=False)
    lock = show_subparsers.add_parser("lock")
    lock.add_argument("lock_id")
    _format(lock)
    lock.set_defaults(handler=handle_registry_show, load_workspace_library=False)

    rebuild = registry_subparsers.add_parser("rebuild-catalog", help="Atomically rebuild only the disposable derived catalog.")
    rebuild.add_argument("--dry-run", action="store_true")
    rebuild.add_argument("--verify-manifests", action="store_true")
    rebuild.add_argument("--require-manifests-valid", action="store_true")
    _format(rebuild)
    rebuild.set_defaults(handler=handle_registry_rebuild, load_workspace_library=False)

    clear = registry_subparsers.add_parser("clear-lock", help="Remove one user-asserted stale lock after exact fingerprint verification; Core cannot prove staleness.")
    clear.add_argument("lock_id")
    clear.add_argument("--expected-sha256", required=True, type=_sha256)
    clear.add_argument("--force", action="store_true")
    clear.add_argument("--dry-run", action="store_true")
    _format(clear)
    clear.set_defaults(handler=handle_registry_clear_lock, load_workspace_library=False)

    periods = academic_subparsers.add_parser("periods", help="List or validate canonical Academic Period calendars.")
    periods_subparsers = periods.add_subparsers(dest="periods_command")
    period_list = periods_subparsers.add_parser("list")
    period_list.add_argument("--school-year", type=_school_year)
    revision_group = period_list.add_mutually_exclusive_group()
    revision_group.add_argument("--calendar-revision", type=_positive)
    revision_group.add_argument("--all-revisions", action="store_true")
    period_list.add_argument("--period-type", choices=tuple(sorted(ACADEMIC_PERIOD_TYPES)))
    period_list.add_argument("--lifecycle", choices=tuple(sorted(ACADEMIC_PERIOD_LIFECYCLES)))
    period_list.add_argument("--active-on", type=_calendar_date)
    _page(period_list)
    _format(period_list)
    period_list.set_defaults(handler=handle_periods_list, load_workspace_library=False)
    period_validate = periods_subparsers.add_parser("validate")
    period_validate.add_argument("--school-year", type=_school_year)
    period_validate.add_argument("--strict", action="store_true")
    _format(period_validate)
    period_validate.set_defaults(handler=handle_periods_validate, load_workspace_library=False)


def _add_workspace_parser(subparsers: argparse._SubParsersAction[Any]) -> None:
    workspace = subparsers.add_parser(
        "workspace",
        help="Show, set, validate, or reset the shared PDS workspace root.",
        description=(
            "Manage the shared Paper Data Suite workspace root. Reset clears "
            "only the saved preference and never deletes workspace files."
        ),
    )
    workspace_subparsers = workspace.add_subparsers(dest="workspace_command")

    classroom_menu = workspace_subparsers.add_parser(
        "menu", help="Open the interactive Workspace & Classroom Management menu.",
    )
    classroom_menu.set_defaults(handler=handle_classroom_menu, load_workspace_library=False)

    show_parser = workspace_subparsers.add_parser(
        "show",
        help="Show current workspace status without creating files.",
        description=(
            "Show current workspace status without creating files. Displays "
            "the resolved workspace root, resolution source, filesystem "
            "status, saved config path, default workspace root, and marker "
            "status."
        ),
    )
    show_parser.set_defaults(
        handler=handle_workspace_show,
        load_workspace_library=False,
    )

    set_parser = workspace_subparsers.add_parser(
        "set",
        help="Validate/create and save a workspace root preference.",
        description=(
            "Validate or create the selected workspace root, create core "
            "workspace metadata, then save the selected path as the user "
            "workspace preference. This does not move or delete files."
        ),
    )
    set_parser.add_argument("path", help="Workspace root folder to save.")
    set_parser.set_defaults(
        handler=handle_workspace_set,
        load_workspace_library=False,
    )

    validate_parser = workspace_subparsers.add_parser(
        "validate",
        help="Validate/create the current resolved workspace root.",
        description=(
            "Validate or create the current resolved workspace root using "
            "normal precedence. This may create the workspace root and "
            ".pds/workspace.json marker, but it does not create standards "
            "libraries or module-specific folders."
        ),
    )
    validate_parser.set_defaults(
        handler=handle_workspace_validate,
        load_workspace_library=False,
    )

    reset_parser = workspace_subparsers.add_parser(
        "reset",
        help="Clear the saved workspace preference without deleting files.",
        description=(
            "Clear only the saved workspace preference. No workspace files "
            "are deleted. If PDS_WORKSPACE_ROOT is set, it still takes "
            "precedence after reset."
        ),
    )
    reset_parser.set_defaults(
        handler=handle_workspace_reset,
        load_workspace_library=False,
    )

    paths_parser = workspace_subparsers.add_parser(
        "paths",
        help="Explain workspace paths and resolution precedence.",
        description=(
            "Explain workspace resolution precedence: explicit command path, "
            "PDS_WORKSPACE_ROOT, saved preference, and default workspace root. "
            "This command is read-only."
        ),
    )
    paths_parser.set_defaults(
        handler=handle_workspace_paths,
        load_workspace_library=False,
    )

    for command_name, handler in (
        ("preference-preview", handle_workspace_preference_preview),
        ("preference-commit", handle_workspace_preference_commit),
    ):
        preference = workspace_subparsers.add_parser(
            command_name,
            help=(
                "Review a saved-workspace preference change without writing."
                if command_name == "preference-preview"
                else "Commit one reviewed saved-workspace preference change."
            ),
            description=(
                "Operate on the per-user saved preference, not --workspace. "
                "Use 'set PATH' or 'reset'. This is noninteractive and never "
                "alters historical workspace data."
            ),
        )
        actions = preference.add_subparsers(dest="preference_action")
        for action in ("set", "reset"):
            command = actions.add_parser(action)
            if action == "set":
                command.add_argument(
                    "path",
                    help="Destination workspace root to save after confirmation.",
                )
            if command_name == "preference-commit":
                command.add_argument(
                    "--expected-current-state-token",
                    required=True,
                    help="Opaque current-state token from preference-preview.",
                )
                command.add_argument(
                    "--expected-candidate-state-token",
                    required=True,
                    help="Opaque candidate-state token from preference-preview.",
                )
                command.add_argument(
                    "--confirm",
                    action="store_true",
                    help="Explicitly approve the exact previously reviewed change.",
                )
            _format(command)
            command.set_defaults(
                handler=handler,
                load_workspace_library=False,
            )

    for operation, handler in (
        ("year-preview", handle_year_preview),
        ("year-commit", handle_year_commit),
    ):
        year_parser = workspace_subparsers.add_parser(
            operation,
            help=(
                "Preview a canonical school-year transition without writing."
                if operation == "year-preview"
                else "Commit an exactly reviewed school-year transition."
            ),
        )
        year_actions = year_parser.add_subparsers(dest="year_action")
        for action in ("open", "close"):
            command = year_actions.add_parser(action)
            if action == "open":
                command.add_argument(
                    "year",
                    type=_school_year,
                    help="Canonical academic school year (YYYY-YYYY).",
                )
            command.add_argument(
                "--effective-at",
                type=_aware_datetime,
                required=True,
                help="Reviewed ISO timestamp with explicit UTC offset.",
            )
            if operation == "year-commit":
                command.add_argument(
                    "--expected-current-state-token",
                    required=True,
                    help="Current-state token from the exact year-preview.",
                )
                command.add_argument(
                    "--expected-candidate-state-token",
                    required=True,
                    help="Candidate-state token from the exact year-preview.",
                )
                command.add_argument(
                    "--confirm",
                    action="store_true",
                    help="Approve exactly the reviewed transition.",
                )
            _format(command)
            command.set_defaults(
                handler=handler,
                load_workspace_library=False,
            )

    for operation in ("class-preview", "class-commit", "class-recovery"):
        command = workspace_subparsers.add_parser(
            operation,
            help="Review, create or inspect a canonical empty class.",
        )
        command.add_argument("class_id", type=_identifier)
        command.add_argument("school_year", type=_school_year)
        command.add_argument("--created-at", type=_aware_datetime, required=True)
        if operation == "class-commit":
            command.add_argument("--expected-current-state-token", required=True)
            command.add_argument("--expected-candidate-state-token", required=True)
            command.add_argument("--confirm", action="store_true")
        _format(command)
        command.set_defaults(
            handler=handle_class_creation,
            load_workspace_library=False,
        )

    for operation in ("standards-inspect", "standards-preview", "standards-commit"):
        command = workspace_subparsers.add_parser(
            operation, help="Inspect or review an exact Standards membership change."
        )
        if operation != "standards-inspect":
            command.add_argument("action", choices=("add", "remove", "set"))
            command.add_argument("profile_id")
            command.add_argument("standard_ids", nargs="*")
        if operation == "standards-commit":
            command.add_argument("--expected-current-state-token", required=True)
            command.add_argument("--expected-candidate-state-token", required=True)
            command.add_argument("--confirm", action="store_true")
        _format(command)
        command.set_defaults(handler=handle_guarded_standards, load_workspace_library=False)


def _add_validate_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    validate_parser = standards_subparsers.add_parser(
        "validate",
        help="Validate the active workspace standards library.",
        description=(
            "Validate the active workspace standards library. A missing "
            "standards/library.json is valid and is treated as an empty "
            "library without creating workspace artifacts. standard_id and "
            "profile_id values are durable references."
        ),
    )
    validate_parser.set_defaults(handler=handle_standards_validate)


def _add_validate_file_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    validate_file_parser = standards_subparsers.add_parser(
        "validate-file",
        help="Validate an external standards library JSON file.",
        description=(
            "Validate an external canonical StandardsLibrary JSON file without "
            "importing it or reading the workspace library. standard_id and "
            "profile_id values are durable references."
        ),
    )
    validate_file_parser.add_argument("path", help="Standards library JSON file.")
    validate_file_parser.set_defaults(
        handler=handle_standards_validate_file,
        load_workspace_library=False,
    )


def _add_menu_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    menu_parser = standards_subparsers.add_parser(
        "menu",
        help="Open a teacher-facing interactive standards management menu.",
        description=(
            "Open a plain-text teacher-facing menu for browsing standards, "
            "managing profiles, validating, importing, and exporting the "
            "active workspace standards library. standard_id and profile_id "
            "are durable IDs; code and title are display fields. Destructive "
            "standard/profile deletion is not supported."
        ),
    )
    menu_parser.set_defaults(handler=handle_standards_menu)


def _add_import_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    import_parser = standards_subparsers.add_parser(
        "import",
        help="Import a full standards library JSON file.",
        description=(
            "Import a canonical StandardsLibrary JSON file. Full-library import "
            "requires an explicit mode such as --replace; replacing an existing "
            "workspace library also requires --overwrite. Merge/upsert import "
            "is future work. standard_id and profile_id values are durable "
            "references."
        ),
    )
    import_parser.add_argument("path", help="Standards library JSON file to import.")
    import_parser.add_argument(
        "--replace",
        action="store_true",
        help="Replace the workspace library with the validated import file.",
    )
    import_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow --replace to overwrite an existing workspace library.",
    )
    import_parser.set_defaults(
        handler=handle_standards_import,
        load_workspace_library=False,
    )


def _add_export_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    export_parser = standards_subparsers.add_parser(
        "export",
        help="Export the active workspace standards library.",
        description=(
            "Export canonical StandardsLibrary JSON with durable standard_id "
            "and profile_id values preserved. code and title are display "
            "fields. Existing target files are refused unless --overwrite is "
            "supplied."
        ),
    )
    export_parser.add_argument("path", help="Target standards library JSON file.")
    export_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite the target export file if it already exists.",
    )
    export_parser.set_defaults(handler=handle_standards_export)


def _add_starter_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    starter_parser = standards_subparsers.add_parser(
        "starter",
        help="Discover, validate, preview, and install starter standards packs.",
        description=(
            "Work with bundled starter standards packs. Starter install merges "
            "missing definitions and profiles into the canonical workspace "
            "standards/library.json, skips identical existing records, and "
            "requires --overwrite before replacing conflicting starter records. "
            "Installed profile_id values reference durable standard_id values."
        ),
    )
    starter_subparsers = starter_parser.add_subparsers(dest="starter_command")

    list_parser = starter_subparsers.add_parser(
        "list",
        help="List bundled starter standards packs.",
        description=(
            "List bundled starter standards packs without reading or writing "
            "the workspace standards library. Installed profile_id values "
            "reference durable standard_id values."
        ),
    )
    list_parser.set_defaults(
        handler=handle_starter_standards_list,
        load_workspace_library=False,
    )

    preview_parser = starter_subparsers.add_parser(
        "preview",
        help="Preview one starter standards pack.",
        description=(
            "Preview starter standards pack metadata, counts, and profile IDs "
            "without writing workspace files. Profiles store durable "
            "profile_id values and member standard_id references."
        ),
    )
    preview_parser.add_argument("pack_id", help="Starter standards pack ID.")
    preview_parser.set_defaults(
        handler=handle_starter_standards_preview,
        load_workspace_library=False,
    )

    validate_parser = starter_subparsers.add_parser(
        "validate",
        help="Validate one or all starter standards packs.",
        description=(
            "Validate bundled starter standards pack JSON against the "
            "StandardsLibrary model without writing workspace files. Validation "
            "checks profile_id and standard_id references."
        ),
    )
    validate_parser.add_argument(
        "pack_id",
        nargs="?",
        help="Optional starter standards pack ID. Validates all packs if omitted.",
    )
    validate_parser.set_defaults(
        handler=handle_starter_standards_validate,
        load_workspace_library=False,
    )

    install_parser = starter_subparsers.add_parser(
        "install",
        help="Install a starter standards pack into the workspace library.",
        description=(
            "Install one starter standards pack into the canonical workspace "
            "standards/library.json. Missing records are merged, identical "
            "records are skipped, and conflicting existing records are refused "
            "unless --overwrite is supplied. Installation does not record "
            "standards usage events. Installed profile_id values reference "
            "durable standard_id values."
        ),
    )
    install_parser.add_argument("pack_id", help="Starter standards pack ID.")
    install_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace conflicting existing standards/profile records from the pack.",
    )
    install_parser.set_defaults(handler=handle_starter_standards_install)


def _add_list_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    list_parser = standards_subparsers.add_parser(
        "list",
        help="List standards by durable standard_id.",
        description=(
            "List standards. standard_id is durable; code is display-facing and "
            "may not be unique."
        ),
    )
    add_standard_filters(list_parser)
    list_parser.set_defaults(handler=handle_standards_list)


def _add_show_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    show_parser = standards_subparsers.add_parser(
        "show",
        help="Show one standard by durable standard_id.",
        description=(
            "Show full read-only details for one standard. standard_id is the "
            "durable Paper Data Suite identifier; code is display-facing and "
            "may not be unique."
        ),
    )
    show_parser.add_argument("standard_id", help="Durable standard_id to show.")
    show_parser.set_defaults(handler=handle_standards_show)


def _add_standard_mutation_parsers(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    add_parser = standards_subparsers.add_parser(
        "add",
        help="Add a new standard definition.",
        description=(
            "Add one standard definition to the canonical workspace "
            "standards/library.json. standard_id is the durable internal ID; "
            "code is a display field and may not be unique. Destructive "
            "standard deletion is not supported."
        ),
    )
    add_standard_mutation_fields(add_parser, include_standard_id=True)
    add_parser.set_defaults(handler=handle_standards_add)

    add_batch_parser = standards_subparsers.add_parser(
        "add-batch",
        help="Atomically add an ordered batch of standard definitions from JSON.",
        description=(
            "Read a UTF-8 JSON request containing exactly one non-empty standards "
            "array and append every definition in order using one atomic canonical "
            "library write. Definitions remain independent records in a flat model."
        ),
    )
    add_batch_parser.add_argument("path", help="Standard-definition batch JSON file.")
    add_batch_parser.set_defaults(handler=handle_standards_add_batch)

    replace_parser = standards_subparsers.add_parser(
        "replace",
        help="Replace an existing standard definition.",
        description=(
            "Replace one existing standard definition in the canonical "
            "workspace standards/library.json. This is full-record "
            "replacement; omitted optional fields are cleared. standard_id is "
            "the durable internal ID; code is a display field and may not be "
            "unique. Destructive standard deletion is not supported."
        ),
    )
    replace_parser.add_argument(
        "standard_id",
        help="Durable standard_id to replace.",
    )
    add_standard_mutation_fields(replace_parser, include_standard_id=False)
    replace_parser.set_defaults(handler=handle_standards_replace)

    upsert_parser = standards_subparsers.add_parser(
        "upsert",
        help="Add or replace a standard definition.",
        description=(
            "Add or replace one standard definition in the canonical workspace "
            "standards/library.json. standard_id is the durable internal ID; "
            "code is a display field and may not be unique. Destructive "
            "standard deletion is not supported."
        ),
    )
    upsert_parser.add_argument(
        "standard_id",
        help="Durable standard_id to add or replace.",
    )
    add_standard_mutation_fields(upsert_parser, include_standard_id=False)
    upsert_parser.set_defaults(handler=handle_standards_upsert)

    retire_parser = standards_subparsers.add_parser(
        "retire",
        help="Mark an existing standard inactive without deleting it.",
        description=(
            "Retire one existing standard by setting active=false in the "
            "canonical workspace standards/library.json. Retire is "
            "non-destructive: the standard remains present and profile or "
            "historical references remain valid. Destructive standard deletion "
            "is not supported."
        ),
    )
    retire_parser.add_argument("standard_id", help="Durable standard_id to retire.")
    retire_parser.add_argument(
        "--force",
        action="store_true",
        help="Return success even if the standard is already inactive.",
    )
    retire_parser.set_defaults(handler=handle_standards_retire)

    reactivate_parser = standards_subparsers.add_parser(
        "reactivate",
        help="Mark an existing retired standard active again.",
        description=(
            "Reactivate one existing standard by setting active=true in the "
            "canonical workspace standards/library.json. Reactivate is "
            "non-destructive and preserves profile or historical references. "
            "Destructive standard deletion is not supported."
        ),
    )
    reactivate_parser.add_argument(
        "standard_id",
        help="Durable standard_id to reactivate.",
    )
    reactivate_parser.add_argument(
        "--force",
        action="store_true",
        help="Return success even if the standard is already active.",
    )
    reactivate_parser.set_defaults(handler=handle_standards_reactivate)


def _add_search_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    search_parser = standards_subparsers.add_parser(
        "search",
        help="Search standards by display text.",
        description=(
            "Search standards read-only. The query is matched against "
            "standard_id, code, names, descriptions, and metadata."
        ),
    )
    search_parser.add_argument("query", help="Case-insensitive text query.")
    add_standard_filters(search_parser)
    search_parser.set_defaults(handler=handle_standards_search)


def _add_browse_value_parsers(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    for name, handler, empty_message in (
        ("subjects", handle_standards_subjects, "No subjects found."),
        ("sources", handle_standards_sources, "No sources found."),
        ("domains", handle_standards_domains, "No domains found."),
        ("categories", handle_standards_categories, "No categories found."),
    ):
        browse_parser = standards_subparsers.add_parser(
            name,
            help=f"List standard {name}.",
            description=f"List standard {name} from the read-only library.",
        )
        add_standard_filters(browse_parser)
        browse_parser.set_defaults(handler=handler, empty_message=empty_message)


def _add_profiles_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    profiles_parser = standards_subparsers.add_parser(
        "profiles",
        help="List standards profiles by durable profile_id.",
        description=(
            "List standards profiles. profile_id is the durable profile "
            "identifier; titles and sources are display fields."
        ),
    )
    add_profile_filters(profiles_parser)
    profiles_parser.set_defaults(handler=handle_standards_profiles)


def _add_profile_parser(
    standards_subparsers: argparse._SubParsersAction[Any],
) -> None:
    profile_parser = standards_subparsers.add_parser(
        "profile",
        help="Inspect one standards profile.",
        description=(
            "Inspect standards profiles read-only. profile_id is the durable "
            "profile identifier."
        ),
    )
    profile_subparsers = profile_parser.add_subparsers(dest="profile_command")

    _add_profile_create_parser(profile_subparsers)
    _add_profile_replace_parser(profile_subparsers)
    _add_profile_membership_parsers(profile_subparsers)
    _add_profile_validate_parser(profile_subparsers)
    _add_profile_show_parser(profile_subparsers)
    _add_profile_import_parser(profile_subparsers)
    _add_profile_export_parser(profile_subparsers)


def _add_profile_create_parser(
    profile_subparsers: argparse._SubParsersAction[Any],
) -> None:
    profile_create_parser = profile_subparsers.add_parser(
        "create",
        help="Create a standards profile by durable profile_id.",
        description=(
            "Create a standards profile. profile_id is the durable profile "
            "identifier. title, source, subject, and course are display or "
            "filtering fields. Repeat --standard to store ordered durable "
            "standard_id membership references. Destructive profile deletion "
            "is not supported in v0.6.0."
        ),
    )
    profile_create_parser.add_argument(
        "--profile-id",
        required=True,
        help="Durable profile_id for the new profile.",
    )
    add_profile_metadata_arguments(profile_create_parser)
    add_profile_standard_arguments(profile_create_parser)
    profile_create_parser.set_defaults(handler=handle_profile_create)


def _add_profile_replace_parser(
    profile_subparsers: argparse._SubParsersAction[Any],
) -> None:
    profile_replace_parser = profile_subparsers.add_parser(
        "replace",
        help="Replace one standards profile by durable profile_id.",
        description=(
            "Replace a full standards profile record. The positional "
            "profile_id is the durable identifier; omitted title, source, "
            "subject, course, description, and --standard membership values "
            "are cleared. Standards membership stores ordered durable "
            "standard_id references. Destructive profile deletion is not "
            "supported in v0.6.0."
        ),
    )
    profile_replace_parser.add_argument(
        "profile_id",
        help="Durable profile_id to replace.",
    )
    add_profile_metadata_arguments(profile_replace_parser)
    add_profile_standard_arguments(profile_replace_parser)
    profile_replace_parser.set_defaults(handler=handle_profile_replace)


def _add_profile_membership_parsers(
    profile_subparsers: argparse._SubParsersAction[Any],
) -> None:
    profile_add_standard_parser = profile_subparsers.add_parser(
        "add-standard",
        help="Add one standard_id reference to a profile.",
        description=(
            "Add one durable standard_id reference to a standards profile. "
            "This edits profile membership only and preserves profile "
            "metadata. Destructive profile deletion is not supported in "
            "v0.6.0."
        ),
    )
    profile_add_standard_parser.add_argument(
        "profile_id",
        help="Durable profile_id whose membership will be edited.",
    )
    profile_add_standard_parser.add_argument(
        "standard_id",
        help="Durable standard_id reference to append to the profile.",
    )
    profile_add_standard_parser.set_defaults(handler=handle_profile_add_standard)

    profile_add_standards_parser = profile_subparsers.add_parser(
        "add-standards",
        help="Atomically add one or more standard_id references to a profile.",
        description=(
            "Append all requested durable standard_id references in argument order "
            "while preserving profile metadata, using one atomic library write."
        ),
    )
    profile_add_standards_parser.add_argument("profile_id")
    profile_add_standards_parser.add_argument("standard_ids", nargs="+")
    profile_add_standards_parser.set_defaults(handler=handle_profile_add_standards)

    profile_remove_standard_parser = profile_subparsers.add_parser(
        "remove-standard",
        help="Remove one standard_id reference from a profile.",
        description=(
            "Remove one durable standard_id reference from profile membership "
            "only. This does not delete the standard definition. Destructive "
            "profile deletion is not supported in v0.6.0."
        ),
    )
    profile_remove_standard_parser.add_argument(
        "profile_id",
        help="Durable profile_id whose membership will be edited.",
    )
    profile_remove_standard_parser.add_argument(
        "standard_id",
        help="Durable standard_id reference to remove from the profile.",
    )
    profile_remove_standard_parser.set_defaults(
        handler=handle_profile_remove_standard
    )

    profile_remove_standards_parser = profile_subparsers.add_parser(
        "remove-standards",
        help="Atomically remove one or more standard_id references from a profile.",
        description=(
            "Remove the complete requested set while preserving remaining order and "
            "profile metadata, using one atomic library write."
        ),
    )
    profile_remove_standards_parser.add_argument("profile_id")
    profile_remove_standards_parser.add_argument("standard_ids", nargs="+")
    profile_remove_standards_parser.set_defaults(
        handler=handle_profile_remove_standards
    )

    profile_set_standards_parser = profile_subparsers.add_parser(
        "set-standards",
        help="Atomically replace only a profile's standard membership.",
        description=(
            "Set ordered membership to repeated --standard values while preserving "
            "all profile metadata. Omitting --standard intentionally clears membership."
        ),
    )
    profile_set_standards_parser.add_argument("profile_id")
    add_profile_standard_arguments(profile_set_standards_parser)
    profile_set_standards_parser.set_defaults(handler=handle_profile_set_standards)


def _add_profile_validate_parser(
    profile_subparsers: argparse._SubParsersAction[Any],
) -> None:
    profile_validate_parser = profile_subparsers.add_parser(
        "validate",
        help="Validate one standards profile by durable profile_id.",
        description=(
            "Validate one standards profile against the active workspace "
            "library without writing files. profile_id is durable and profile "
            "membership stores durable standard_id references. Destructive "
            "profile deletion is not supported in v0.6.0."
        ),
    )
    profile_validate_parser.add_argument(
        "profile_id",
        help="Durable profile_id to validate.",
    )
    profile_validate_parser.set_defaults(handler=handle_profile_validate)


def _add_profile_show_parser(
    profile_subparsers: argparse._SubParsersAction[Any],
) -> None:
    profile_show_parser = profile_subparsers.add_parser(
        "show",
        help="Show one standards profile by durable profile_id.",
        description=(
            "Show full read-only details for one standards profile. profile_id "
            "is durable; title and source are display fields."
        ),
    )
    profile_show_parser.add_argument(
        "profile_id",
        help="Durable profile_id to show.",
    )
    profile_show_parser.set_defaults(handler=handle_profile_show)


def _add_profile_import_parser(
    profile_subparsers: argparse._SubParsersAction[Any],
) -> None:
    profile_import_parser = profile_subparsers.add_parser(
        "import",
        help="Import one standalone standards profile JSON file.",
        description=(
            "Import one canonical StandardsProfile JSON file. Use --add to add "
            "a new durable profile_id without replacing existing profiles. Use "
            "--replace --overwrite to explicitly replace an existing profile."
        ),
    )
    profile_import_parser.add_argument("path", help="Standards profile JSON file.")
    profile_import_parser.add_argument(
        "--add",
        action="store_true",
        help="Add the profile and fail if profile_id already exists.",
    )
    profile_import_parser.add_argument(
        "--replace",
        action="store_true",
        help="Replace an existing profile with the same durable profile_id.",
    )
    profile_import_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Required with --replace to overwrite an existing profile.",
    )
    profile_import_parser.set_defaults(handler=handle_profile_import)


def _add_profile_export_parser(
    profile_subparsers: argparse._SubParsersAction[Any],
) -> None:
    profile_export_parser = profile_subparsers.add_parser(
        "export",
        help="Export one standalone standards profile JSON file.",
        description=(
            "Export one standards profile by durable profile_id. Existing target "
            "files are refused unless --overwrite is supplied. title is a "
            "display field."
        ),
    )
    profile_export_parser.add_argument(
        "profile_id",
        help="Durable profile_id to export.",
    )
    profile_export_parser.add_argument("path", help="Target standards profile JSON file.")
    profile_export_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite the target export file if it already exists.",
    )
    profile_export_parser.set_defaults(handler=handle_profile_export)
