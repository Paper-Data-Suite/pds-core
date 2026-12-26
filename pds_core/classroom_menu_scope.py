"""Recheck the effective selection at the shared menu write boundary."""

from pathlib import Path
from typing import TextIO

from pds_core.classroom_discovery import ClassroomDiscoveryError, _active_year
from pds_core.classroom_menu_outcome import _outcome_notice
from pds_core.teacher_context import (
    SharedTeacherMenuRequest,
    SharedTeacherMenuResult,
    TeacherDurability,
    TeacherMenuExit,
)
from pds_core.workspace import WorkspaceRootError, resolve_workspace_root


def scope_refusal(
    request: SharedTeacherMenuRequest, root: Path, year: str | None, errors: TextIO
) -> SharedTeacherMenuResult | None:
    """Fail closed before invoking a writer on a stale menu review.

    Preserve the caller's original explicit hint (if any). Resolve an implicit
    selection again rather than substituting the pinned reviewed root. Compare
    before inspecting year state, so a newly selected workspace is not opened
    by this check. Existing guarded writers still own state-token/lock checks.
    This observes selection immediately before the writer; it is not a
    cross-process preference lock.
    """
    hint = request.context.workspace_root
    try:
        current = resolve_workspace_root(hint)
        if (
            current == root
            and root.is_dir()
            and _active_year(root) == year
            and resolve_workspace_root(hint) == root
        ):
            return None
    except (ClassroomDiscoveryError, WorkspaceRootError, OSError, ValueError, RuntimeError):
        # Malformed/unreadable configuration or canonical year state is not a
        # reason to substitute the previous source or try another workspace.
        pass
    message = (
        "Save refused. Workspace or school year changed or could not be verified. "
        "Reopen classroom management and review again."
    )
    _outcome_notice(message, file=errors)
    return SharedTeacherMenuResult(
        return_token=request.return_token,
        exit=TeacherMenuExit.FAILED,
        durability=TeacherDurability.NO_CHANGE,
        change_scopes=frozenset(),
        message=f"{message} Revalidate workspace, school year, class, roster and work on return.",
    )
