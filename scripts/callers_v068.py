"""Probe real released writers and Suite eligibility using synthetic local classes."""
from __future__ import annotations

from dataclasses import replace
import importlib
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pds_core
from pds_core.class_metadata import create_class_metadata, write_class_metadata_for_class
from pds_core.classes import load_class_roster, write_class_roster
from pds_core.rosters import RosterWriteError, create_roster
from pds_core.school_years import open_school_year


def exercise(root: Path, module: str, tracked: bool) -> None:
    year = "2026-2027"
    when = datetime(2026, 9, 1, tzinfo=timezone.utc)
    name = "fictional"
    open_school_year(root, year, opened_at=when)
    write_class_metadata_for_class(root, create_class_metadata(name, year, created_at=when))
    rows = [dict(student_id=s, first_name="Test", last_name="Student", period="1")
            for s in ("s1", "s2")]
    original = create_roster(name, rows)
    path = write_class_roster(root, original)
    if tracked:
        from pds_core.enrollment_history import plan_enrollment_baseline, commit_enrollment_baseline
        commit_enrollment_baseline(plan_enrollment_baseline(root, name, year),
                                   confirmed=True, verified_local_admin=True)
    before = {f: f.read_bytes() for f in root.rglob("*") if f.is_file()}
    if module == "quillan":
        api = importlib.import_module("quillan.roster_management")
        plan = api.plan_remove_student(root, name, "s2")
        try:
            api.write_roster_mutation(plan)
        except RosterWriteError:
            assert tracked
        else:
            assert not tracked
    else:
        workflow = importlib.import_module("scoreform.workflows")
        assert workflow.write_roster_csv(str(path), name, "1", rows[:1]) is (not tracked)
    if tracked:
        assert before == {f: f.read_bytes() for f in root.rglob("*") if f.is_file()}
    expected = original if tracked else create_roster(name, rows[:1])
    assert load_class_roster(root, name) == replace(expected, source_path=path)


if __name__ == "__main__":
    assert __debug__ and sys.flags.isolated and sys.prefix != sys.base_prefix
    component = sys.argv[1]
    if component == "scoreform":
        suite = importlib.import_module("paper_data_suite.applications")
        item = suite.collect_application_inventory().for_component("scoreform")
        print(item.status.value, item.reason)
        if pds_core.__version__ == "0.6.8":
            assert item.status.value == "INCOMPATIBLE" and "0.6.7" in item.reason
        else:
            assert item.status.value == "AVAILABLE"
    with tempfile.TemporaryDirectory() as temp:
        exercise(Path(temp) / "untracked", component, False)
        if pds_core.__version__ == "0.6.8":
            exercise(Path(temp) / "tracked", component, True)
    print(component, pds_core.__version__, "PASS")
