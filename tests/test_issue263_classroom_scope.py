"""Exercise the shared menu with two independent synthetic workspaces."""

from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from shutil import copytree

import pytest

from pds_core.class_metadata import (
    create_class_metadata,
    write_class_metadata_for_class,
)
from pds_core.classes import write_class_roster
from pds_core.rosters import create_roster, write_roster
from pds_core.school_years import close_school_year, open_school_year
from pds_core.teacher_context import (
    SharedTeacherMenuRequest,
    TeacherContextHint,
    TeacherDurability,
    TeacherMenuExit,
)
from pds_core.teacher_menus import run_workspace_classroom_menu
from pds_core.workspace import get_workspace_config_path, save_workspace_root


def snapshot(root: Path) -> dict[Path, bytes | None]:
    return {
        p.relative_to(root): p.read_bytes() if p.is_file() else None
        for p in root.rglob("*")
    }


@pytest.mark.parametrize(
    "action",
    [
        "create",
        "first_import",
        "first_add",
        "replace",
        "add",
        "edit",
        "remove",
    ],
)
@pytest.mark.parametrize(
    "change", ["saved", "environment", "year", "invalid", "invalid_utf8", "missing", "empty_env", "pinned", "pinned_env", "same_effective", "none"]
)
def test_confirmation_scope(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    action: str,
    change: str,
) -> None:
    for var in ("HOME", "USERPROFILE", "APPDATA", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(var, str(tmp_path))
    monkeypatch.delenv("PDS_WORKSPACE_ROOT", raising=False)
    assert get_workspace_config_path().is_relative_to(tmp_path)
    root = tmp_path / "a"
    root.mkdir()
    year, key = "2026-2027", "english12_p3"
    start = datetime(2026, 9, 1, tzinfo=timezone.utc)
    open_school_year(root, year, opened_at=start)
    if action != "create":
        write_class_metadata_for_class(
            root, create_class_metadata(key, year, created_at=start)
        )
    rows = [
        {"student_id": ident, "first_name": "Alex", "last_name": name, "period": "3"}
        for ident, name in [("001", "Ash"), ("002", "Bell"), ("003", "Cole")]
    ]
    if action not in {"create", "first_add", "first_import"}:
        write_class_roster(root, create_roster(key, rows))
    csv = tmp_path / "sample.csv"
    write_roster(csv, create_roster(key, rows[::-1]))
    other = copytree(root, tmp_path / "b")
    save_workspace_root(root)
    add = ["A", "004", "Kim", "Dale", "3", "DONE"]
    commands = {
        "first_import": ["I", str(csv), "N"],
        "replace": ["I", str(csv)],
        "first_add": add,
        "add": add,
        "edit": ["1", "E", "period", "5", "DONE"],
        "remove": ["1", "R"],
    }
    steps = (
        ["6", key, "2026-09-08T08:00:00-04:00"]
        if action == "create"
        else ["2", "1", *commands[action]]
    )
    answers = iter([*steps, "C"])
    output, errors = StringIO(), StringIO()
    before: list[dict[Path, bytes | None]] = []
    unchanged = snapshot(other)

    def read() -> str:
        answer = next(answers)
        if answer == "C":
            assert "C. Confirm exact" in output.getvalue()[-150:]
            if change in {"saved", "pinned"}:
                save_workspace_root(other)
            elif change in {"environment", "pinned_env"}:
                monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(other))
            elif change == "year":
                close_school_year(
                    root, closed_at=datetime(2027, 6, 1, tzinfo=timezone.utc)
                )
            elif change == "invalid":
                get_workspace_config_path().write_bytes(b"{")
            elif change == "invalid_utf8":
                get_workspace_config_path().write_bytes(b"\xff")
            elif change == "missing":
                save_workspace_root(tmp_path / "not-created")
            elif change == "same_effective":
                monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(root))
            elif change == "empty_env":
                monkeypatch.setenv("PDS_WORKSPACE_ROOT", "")
            before.append(snapshot(root))
        return answer + "\n"

    hint = TeacherContextHint(workspace_root=root if change in {"pinned", "pinned_env"} else None)
    result = run_workspace_classroom_menu(
        SharedTeacherMenuRequest("Quillan", "test-263", context=hint),
        read_line=read,
        output=output,
        error_output=errors,
        interactive=True,
    )
    assert len(before) == 1, output.getvalue()[-300:]
    assert snapshot(other) == unchanged
    if change in {"none", "pinned", "pinned_env", "same_effective"}:
        assert result.durability is TeacherDurability.COMMITTED, errors.getvalue()
        assert snapshot(root) != before[0]
    else:
        assert result.exit is TeacherMenuExit.FAILED
        assert result.durability is TeacherDurability.NO_CHANGE
        assert not result.change_scopes
        assert snapshot(root) == before[0]
        assert "Save refused" in errors.getvalue()


# Cover every other shared-menu write boundary, not just the seven original
# reproducers. Build entirely new fictional fixtures through Core's services.
@pytest.mark.parametrize("operation", [
    "year_open", "year_close", "standards", "history_establish",
    "history_rebaseline", "history_cleanup", "tracked_remove",
])
@pytest.mark.parametrize("drift", ["saved", "environment", "year", "unchanged", "cancel"])
def test_additional_shared_menu_boundaries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, operation: str, drift: str
) -> None:
    from pds_core import enrollment_history as history
    from pds_core._enrollment_history_storage import read_history
    import pds_core._enrollment_history_storage as storage
    from pds_core.standards import (
        StandardDefinition, StandardsLibrary, StandardsProfile,
        standards_library_path, write_standards_library,
    )

    # Ensure the saved preference used to reproduce the bug belongs to this
    # disposable test profile, never the launching teacher's profile.
    profile = tmp_path / "configuration"
    profile.mkdir()
    for var in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(var, str(profile))
    monkeypatch.delenv("PDS_WORKSPACE_ROOT", raising=False)
    assert get_workspace_config_path().is_relative_to(profile)
    root = tmp_path / "a"
    root.mkdir()
    year = "2030-2031"
    cls = "fictional-class"
    start = datetime(2030, 9, 1, tzinfo=timezone.utc)
    end = datetime(2031, 6, 1, tzinfo=timezone.utc)
    if operation != "year_open":
        open_school_year(root, year, opened_at=start)
    caller = "Quillan"
    review = None
    if operation == "year_open":
        choices = ["5", "1", year, start.isoformat()]
    elif operation == "year_close":
        choices = ["5", "2", end.isoformat()]
    elif operation == "standards":
        write_standards_library(standards_library_path(root), StandardsLibrary(
            standards=(
                StandardDefinition("fiction:one", "ONE", "Fiction", "One", "First fictional standard"),
                StandardDefinition("fiction:two", "TWO", "Fiction", "Two", "Second fictional standard"),
            ),
            profiles=(StandardsProfile("fiction", ("fiction:one",), title="Fiction"),),
        ))
        choices = ["3", "3", "1", "fiction", "fiction:two"]
    else:
        write_class_metadata_for_class(
            root, create_class_metadata(cls, year, created_at=start)
        )
        rows = [
            {"student_id": "f001", "first_name": "Fiction", "last_name": "One", "period": "1"},
            {"student_id": "f002", "first_name": "Fiction", "last_name": "Two", "period": "1"},
        ]
        write_class_roster(root, create_roster(cls, rows))
        if operation == "history_establish":
            caller = "PDS Core"
            choices = ["2", "1", "H", "LOCAL ONLY"]
        else:
            history.commit_enrollment_baseline(
                history.plan_enrollment_baseline(root, cls, year),
                confirmed=True, verified_local_admin=True,
            )
            if operation == "tracked_remove":
                choices = ["2", "1", "1", "R"]
            else:
                candidate = create_roster(cls, rows[:1])
                mutation = history.plan_enrollment_import(root, cls, year, candidate)

                def interruption(*args: object, **kwargs: object) -> None:
                    raise OSError("fictional interruption")

                with monkeypatch.context() as injected:
                    if operation == "history_rebaseline":
                        injected.setattr(history, "finalize_live_transition_locked", interruption)
                    else:
                        injected.setattr(storage, "cleanup_finalized_preparation_locked", interruption)
                    with pytest.raises(history.EnrollmentCommitError):
                        history.commit_enrollment_import(mutation, candidate, confirmed=True)
                review = history.plan_enrollment_recovery(root, cls, year)
                original_inventory = read_history(root, review.scope)
                assert original_inventory.pending is not None
                choices = ["2", "1", "H"]
    other = copytree(root, tmp_path / "b")
    save_workspace_root(root)
    other_before = snapshot(other)
    before: list[dict[Path, bytes | None]] = []
    output, errors = StringIO(), StringIO()
    inputs = iter([*choices, "B" if drift == "cancel" else "C"])

    def read() -> str:
        answer = next(inputs, "Q")
        if "Confirm " in output.getvalue()[-150:] and not before:
            assert answer in {"B", "C"}
            if drift in {"saved", "cancel"}:
                save_workspace_root(other)
            elif drift == "environment":
                monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(other))
            elif drift == "year":
                if operation == "year_open":
                    open_school_year(root, year, opened_at=start)
                else:
                    close_school_year(root, closed_at=end)
            before.append(snapshot(root))
        return answer + "\n"

    result = run_workspace_classroom_menu(
        SharedTeacherMenuRequest(caller, "test-extra-263"),
        read_line=read, output=output, error_output=errors, interactive=True,
    )
    assert len(before) == 1, output.getvalue()[-500:] + errors.getvalue()
    assert result.return_token == "test-extra-263"
    assert "Revalidate workspace" in result.message
    assert snapshot(other) == other_before
    if drift == "unchanged":
        assert result.durability is TeacherDurability.COMMITTED, errors.getvalue()
        assert snapshot(root) != before[0]
        if review is not None:
            inventory = read_history(root, review.scope)
            assert inventory.pending is None
            assert inventory.records[:len(original_inventory.records)] == original_inventory.records
            if operation == "history_rebaseline":
                assert inventory.records[-1].kind == "rebaseline"
                assert inventory.records[-1].removals == ()
        if operation == "tracked_remove":
            membership = history.query_enrollment_membership(root, cls, year, "f001")
            assert membership.status == "historically_verified"
            assert membership.history_integrity == "coherent"
    else:
        assert result.durability is TeacherDurability.NO_CHANGE
        assert not result.change_scopes
        assert snapshot(root) == before[0]
        if drift != "cancel":
            assert result.exit is TeacherMenuExit.FAILED
            assert "Save refused" in errors.getvalue()
        if review is not None:
            inventory = read_history(root, review.scope)
            assert inventory == original_inventory


def test_scope_guard_does_not_read_new_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from pds_core import classroom_menu_scope

    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(b))
    calls: list[Path] = []

    def year_reader(root: Path) -> str | None:
        calls.append(root)
        raise AssertionError("A different workspace must not be read.")

    monkeypatch.setattr(classroom_menu_scope, "_active_year", year_reader)
    result = classroom_menu_scope.scope_refusal(
        SharedTeacherMenuRequest("Quillan", "scope-263"), a, None, StringIO(),
    )
    assert result is not None
    assert result.exit is TeacherMenuExit.FAILED
    assert result.durability is TeacherDurability.NO_CHANGE
    assert calls == []


def test_scope_guard_refusal_survives_closed_error_stream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from pds_core.classroom_menu_scope import scope_refusal

    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(tmp_path / "changed"))
    errors = StringIO()
    errors.close()
    result = scope_refusal(
        SharedTeacherMenuRequest("Quillan", "scope-263"), tmp_path, None, errors
    )
    assert result is not None
    assert result.durability is TeacherDurability.NO_CHANGE
    assert "Save refused" in result.message

def test_guard_rechecks_selection_after_year_observation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from pds_core import classroom_menu_scope

    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    for var in ("HOME", "USERPROFILE", "APPDATA", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(var, str(tmp_path))
    monkeypatch.delenv("PDS_WORKSPACE_ROOT", raising=False)
    assert get_workspace_config_path().is_relative_to(tmp_path)
    save_workspace_root(a)
    from pds_core.classroom_discovery import _active_year as real

    def read_then_change(root: Path) -> str | None:
        result = real(root)
        save_workspace_root(b)
        return result

    monkeypatch.setattr(classroom_menu_scope, "_active_year", read_then_change)
    result = classroom_menu_scope.scope_refusal(
        SharedTeacherMenuRequest("Quillan", "scope-263"), a, None, StringIO()
    )
    assert result is not None
    assert result.durability is TeacherDurability.NO_CHANGE
    assert snapshot(a) == snapshot(b) == {}
