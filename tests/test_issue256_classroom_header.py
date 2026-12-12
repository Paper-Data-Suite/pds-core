"""Core classroom header policy: supported terminals green, captures plain."""

from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import pytest

from pds_core import _teacher_terminal
from pds_core.classroom_menu_readonly import run_classroom_student_edit_preview
from pds_core.cli_support import screen
from pds_core.school_years import open_school_year
from pds_core.teacher_context import SharedTeacherMenuRequest, TeacherContextHint
from tests.test_issue256_enrollment_transactions import YEAR, setup_class


class TerminalBuffer(StringIO):
    def isatty(self) -> bool:
        return True


@pytest.mark.parametrize("terminal,vt,no_color,green", [
    (True, True, "", True),
    (True, False, "", False),
    (True, True, "1", False),
    (False, True, "", False),
])
def test_classroom_and_enrollment_review_header_policy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    terminal: bool, vt: bool, no_color: str, green: bool,
) -> None:
    setup_class(tmp_path)
    open_school_year(tmp_path, YEAR,
                     opened_at=datetime(2026, 9, 1, tzinfo=timezone.utc))
    monkeypatch.setattr(screen, "clear_screen", lambda output: None)
    monkeypatch.setattr(_teacher_terminal, "_is_windows", lambda: True)
    monkeypatch.setattr(_teacher_terminal, "_windows_vt_enabled", lambda output: vt)
    monkeypatch.setenv("NO_COLOR", no_color)
    monkeypatch.delenv("TERM", raising=False)
    request = SharedTeacherMenuRequest(
        caller_application="PDS Core", return_token="synthetic",
        context=TeacherContextHint(workspace_root=tmp_path),
    )
    choices = iter(["2", "1", "H", "B", "B", "B", "B"])
    out = TerminalBuffer() if terminal else StringIO()
    err = StringIO()
    run_classroom_student_edit_preview(
        request, read_line=lambda: next(choices), output=out, error_output=err,
    )
    transcript = out.getvalue()
    expected = "\x1b[32mPDS Core\x1b[0m" if green else "PDS Core"
    assert f"{expected}\nClass roster\n" in transcript
    assert f"{expected}\nReview enrollment observation\n" in transcript
    if green:
        assert "\nPDS Core\n" not in transcript
        assert transcript.count("\x1b[32m") == transcript.count("\x1b[0m")
    else:
        assert "\x1b" not in transcript
    assert not err.getvalue()
    assert not (tmp_path / "classes" / "synthetic" / "enrollment_history").exists()
