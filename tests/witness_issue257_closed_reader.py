"""Characterize the old closed vocabulary only, outside normal test collection."""
import json
from pathlib import Path

import pytest

from pds_core.academic_catalog import (
    AcademicCatalogSourceError,
    PublicationCatalogQuery,
    query_publication_catalog,
    rebuild_academic_catalog,
)
from pds_core.publication_records import publication_record_to_dict
from pds_core.publication_storage import (
    PublicationManifestIntegrityError,
    PublicationReadError,
    list_publication_ids,
    list_publication_records,
    load_publication_record,
    verify_publication_manifest,
    write_publication_record,
)
from pds_core.registry_audit import RegistryAuditOptions, audit_academic_registry
from pds_core.registry_paths import publication_record_path
from pds_core.routing_models import ModuleWorkRef
from tests.test_publication_storage import PUB1, PUB2, publication


@pytest.mark.parametrize("field", ["publication_kind", "capabilities"])
def test_unknown_vocabulary_blocks_listing(tmp_path: Path, field: str) -> None:
    """Perturb exactly one field on a known readable control. No producer schema."""
    first = publication(tmp_path, ModuleWorkRef("portia", "class_a", "support"))
    second = publication(
        tmp_path, ModuleWorkRef("portia", "class_b", "support"), publication_id=PUB2,
    )
    write_publication_record(tmp_path, first)
    write_publication_record(tmp_path, second)
    assert list_publication_records(tmp_path) == (first, second)
    rebuild_academic_catalog(tmp_path)
    query = PublicationCatalogQuery(class_id="class_a", publication_kind="intervention_record_set")
    assert [row.publication_id for row in query_publication_catalog(tmp_path, query)] == [PUB1]
    assert {row.publication_id for row in query_publication_catalog(tmp_path)} == {PUB1, PUB2}
    data = publication_record_to_dict(second)
    data[field] = "unknown_kind" if field == "publication_kind" else ["unknown_capability"]
    publication_record_path(tmp_path, PUB2).write_text(json.dumps(data), encoding="utf-8")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(PublicationReadError):
        list_publication_ids(tmp_path)
    assert load_publication_record(tmp_path, PUB1) == first
    with pytest.raises(PublicationReadError):
        load_publication_record(tmp_path, PUB2)
    with pytest.raises(PublicationReadError):
        list_publication_records(tmp_path)
    report = audit_academic_registry(tmp_path, options=RegistryAuditOptions(
        scopes=("publications",), discover_installed_producer_profiles=False,
    ))
    assert not report.canonical_valid
    assert any(item.code == "publications.record_invalid" for item in report.findings)
    with pytest.raises(AcademicCatalogSourceError, match="Invalid Publication Record"):
        rebuild_academic_catalog(tmp_path)
    # Even a readable previous catalog cannot clear a canonical error.
    assert {row.publication_id for row in query_publication_catalog(tmp_path)} == {PUB1, PUB2}
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


def test_catalog_cannot_authorize_changed_manifest(tmp_path: Path) -> None:
    record = publication(tmp_path, ModuleWorkRef("portia", "class_a", "support"))
    write_publication_record(tmp_path, record)
    path = verify_publication_manifest(tmp_path, record)
    rebuild_academic_catalog(tmp_path)
    raw = path.read_bytes()
    assert raw.count(b"1") == 1
    path.write_bytes(raw.replace(b"1", b"2"))
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert [row.publication_id for row in query_publication_catalog(tmp_path)] == [PUB1]
    assert load_publication_record(tmp_path, PUB1) == record
    with pytest.raises(PublicationManifestIntegrityError):
        verify_publication_manifest(tmp_path, record)
    report = audit_academic_registry(tmp_path, options=RegistryAuditOptions(
        scopes=("publications", "manifests"), discover_installed_producer_profiles=False,
    ))
    assert report.canonical_valid and report.manifests_valid is False
    assert any(item.code == "manifests.digest_mismatch" for item in report.findings)
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
