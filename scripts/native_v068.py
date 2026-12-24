"""Offline installed-only synthetic cross-version and filesystem checks."""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import pds_core
from pds_core.academic_catalog import rebuild_academic_catalog, query_publication_catalog
from pds_core.publication_records import PublicationRecord
from pds_core.publication_storage import write_publication_record
from pds_core.routing_models import ModuleWorkRef

NOW = datetime(2026, 9, 1, tzinfo=timezone.utc)


def catalog(root: Path, control: Path) -> None:
    work = ModuleWorkRef("portia", "fictional", "support")
    name = "classes/fictional/modules/portia/work/support/exports/1.json"
    path = root / name
    path.parent.mkdir(parents=True)
    path.write_bytes(b"{}")
    record = PublicationRecord(
        "1", "publication_record", "pub_" + "1"*32, work, None,
        "intervention_record_set", ("intervention_status",), "support", 1,
        "1", name, "sha256", hashlib.sha256(b"{}").hexdigest(), NOW, None, None,
    )
    write_publication_record(root, record)
    assert rebuild_academic_catalog(root).metadata.schema_version == 1
    code = """
import pds_core, sys
from pds_core.academic_catalog import query_publication_catalog, rebuild_academic_catalog
assert pds_core.__version__ == '0.6.7'
assert [p.publication_id for p in query_publication_catalog(sys.argv[1])] == ['pub_'+'1'*32]
assert rebuild_academic_catalog(sys.argv[1]).metadata.schema_version == 1
"""
    subprocess.run([str(control), "-I", "-c", code, str(root)], check=True)
    assert [r.publication_id for r in query_publication_catalog(root)] == [record.publication_id]


def classroom(root: Path) -> None:
    from pds_core.class_metadata import create_class_metadata, write_class_metadata_for_class
    from pds_core.classes import write_class_roster
    from pds_core.enrollment_history import (
        plan_enrollment_baseline, commit_enrollment_baseline, query_enrollment_membership,
    )
    from pds_core.reviewed_roster import plan_reviewed_roster, commit_reviewed_roster
    from pds_core.rosters import create_roster, RosterWriteError
    from pds_core.school_years import open_school_year
    year = "2026-2027"
    key = "fictional"
    open_school_year(root, year, opened_at=NOW)
    write_class_metadata_for_class(root, create_class_metadata(key, year, created_at=NOW))
    rows = [dict(student_id=s, first_name="Synthetic", last_name="Test", period="1")
            for s in ("s1", "s2")]
    path = write_class_roster(root, create_roster(key, rows))
    proposal = create_roster(key, rows[:1])
    args = (root, key, year)
    review = plan_enrollment_baseline(*args)
    commit_enrollment_baseline(review, confirmed=True, verified_local_admin=True)
    backup = shutil.copytree(root, root.with_name("separate"))
    before = path.read_bytes()
    try:
        write_class_roster(root, proposal, overwrite=True)
    except RosterWriteError:
        assert before == path.read_bytes()
    else:
        raise RuntimeError("Legacy overwrite succeeded")
    plan = plan_reviewed_roster(*args, proposal)
    commit_reviewed_roster(plan, *args, proposal, confirmed=True)
    assert query_enrollment_membership(*args, "s2").status == "historically_verified"
    assert query_enrollment_membership(backup, key, year, "s2").status == "current"
    assert (backup / path.relative_to(root)).read_bytes() == before


def junctions(root: Path) -> None:
    from pds_core import local_open
    from pds_core._enrollment_history_storage import require_history_absent_locked
    from pds_core._enrollment_history import EnrollmentHistoryError
    source = root / "source"
    source.mkdir(parents=True)
    marker = source / "preserve"
    marker.write_bytes(b"fictional")
    folder = root / "classes" / "fictional"
    folder.mkdir(parents=True)
    link = folder / "enrollment_history"
    local_open._create_windows_junction(link, source)
    try:
        try:
            require_history_absent_locked(root, "fictional")
        except EnrollmentHistoryError:
            pass
        else:
            raise RuntimeError("Redirect accepted")
    finally:
        local_open._remove_viewer_junction(link)
    alias = folder / ("v_" + "a"*32)
    local_open._create_windows_junction(alias, source)
    try:
        local_open._prune_stale_aliases(folder)
        assert local_open._is_reparse_point(alias)
        future = time.time() + local_open._WINDOWS_VIEWER_ALIAS_RETENTION_SECONDS + 120
        with patch.object(time, "time", return_value=future):
            local_open._prune_stale_aliases(folder)
        assert not alias.exists() and marker.read_bytes() == b"fictional"
    finally:
        if alias.exists() and local_open._is_reparse_point(alias):
            local_open._remove_viewer_junction(alias)


if __name__ == "__main__":
    if not __debug__ or not sys.flags.isolated or sys.prefix == sys.base_prefix:
        raise RuntimeError("Require unoptimized isolated venv")
    assert pds_core.__version__ == "0.6.8"
    assert Path(pds_core.__file__).is_relative_to(sys.prefix)
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        classroom(base / "classroom")
        catalog(base / "catalog", Path(sys.argv[1]))
        junctions(base / "filesystem")
    print("Installed classroom, separate restore, bidirectional catalog and junctions passed")
