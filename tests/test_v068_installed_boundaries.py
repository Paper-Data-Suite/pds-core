"""Cross-version checks also runnable against the two installed wheels."""
from __future__ import annotations

import sys
from pathlib import Path
import subprocess

import pytest

from pds_core.academic_catalog import rebuild_academic_catalog
from pds_core.publication_storage import write_publication_record
from pds_core.registry_paths import academic_catalog_path
from tests.test_issue257_evidence import PROFILE, setup


def test_legacy_mixed_reader(tmp_path: Path) -> None:
    _, record = setup(tmp_path)
    write_publication_record(tmp_path, record, evidence_activation=PROFILE)
    rebuilt = rebuild_academic_catalog(tmp_path)
    assert rebuilt.metadata.schema_version == 2
    before = academic_catalog_path(tmp_path).read_bytes()
    # Run a genuine stable interpreter only in the dedicated installed harness.
    if __name__ == "__main__":
        subprocess.run([sys.argv[1], "-I", "-c", """
from pathlib import Path
import pds_core,sys
from pds_core.academic_catalog import (
    query_publication_catalog, rebuild_academic_catalog, AcademicCatalogError
)
from pds_core.publication_storage import (
    list_publication_ids, list_publication_records, PublicationReadError
)
assert pds_core.__version__ == "0.6.7"
for operation, error in [(query_publication_catalog, AcademicCatalogError),
                         (rebuild_academic_catalog, AcademicCatalogError),
                         (list_publication_ids, PublicationReadError),
                         (list_publication_records, PublicationReadError)]:
    try:
        operation(Path(sys.argv[1]))
    except error:
        continue
    raise AssertionError(operation)
""", str(tmp_path)], check=True)
    assert academic_catalog_path(tmp_path).read_bytes() == before


def test_unapproved_profile(tmp_path: Path) -> None:
    from dataclasses import replace
    from pds_core.publication_storage import PublicationIntegrityError, list_publication_ids
    _, record = setup(tmp_path)
    incompatible = replace(PROFILE, supported_core_publication_schema_versions=frozenset({"2"}))
    with pytest.raises(PublicationIntegrityError):
        write_publication_record(tmp_path, record, evidence_activation=incompatible)
    assert not list_publication_ids(tmp_path)


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as location:
        test_legacy_mixed_reader(Path(location))
    print("Legacy reader refused schema 2, both listings and rebuild without changing catalog")
