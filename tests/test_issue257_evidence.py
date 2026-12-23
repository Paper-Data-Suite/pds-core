"""Synthetic canonical observations. No producer payload or student permission."""
from dataclasses import replace
from pathlib import Path

import pytest

from pds_core import publication_storage as storage
from pds_core.academic_catalog import rebuild_academic_catalog, query_publication_catalog
from pds_core.academic_work_registration_storage import (
    write_academic_work_registration as save, AcademicWorkRegistrationConflictError,
)
from pds_core.academic_work_registrations import AcademicWorkRegistration
from pds_core.publication_records import PublicationRecord
from pds_core.publication_compatibility import PublicationProducerProfile, evidence_contract
from pds_core.registry_services import (
    PublicationManifestRequest, PublicationWithdrawalRequest,
    RegistryServiceConflictError, publish_manifest_revision,
    supersede_manifest_revision, withdraw_publication,
)
from pds_core.routing_models import ModuleRecordRef, ModuleWorkRef
from tests.test_publication_storage import publication, registration, prepare_manifest

WORK = ModuleWorkRef("concord", "c1", "a1")
SOURCE = ModuleRecordRef("concord", "activity", "a1", "concord_activity_v1")
PROFILE = PublicationProducerProfile(
    "concord", "Synthetic", frozenset({"1"}), frozenset({"concord_academic_work_v1"}),
    (evidence_contract(),),
)


def setup(root: Path, state: str = "active") -> tuple[AcademicWorkRegistration, PublicationRecord]:
    anchor = replace(registration(WORK, state), producer_contract_version="concord_academic_work_v1",
                     work_kind="collaborative_activity", source_records=(SOURCE,))
    prepare_manifest(root, WORK, 1)
    save(root, anchor, expected_current_revision=None)
    record = replace(publication(root, WORK, kind="academic_result_set"),
                     publication_kind="academic_evidence_set", source_record=SOURCE,
                     capabilities=("academic_observations",), record_set_id="academic_evidence",
                     manifest_contract_version="concord_academic_evidence_manifest_v1")
    return anchor, record


def request(p: PublicationRecord) -> PublicationManifestRequest:
    return PublicationManifestRequest(
        p.work, p.source_record, p.publication_kind, p.capabilities, p.record_set_id,
        p.record_set_revision, p.manifest_contract_version, p.manifest_path,
        p.academic_work_registration_revision, p.manifest_digest, PROFILE,
    )


@pytest.mark.parametrize("state", ["planned", "closed", "cancelled", "active"])
def test_activation(tmp_path: Path, state: str) -> None:
    _, p = setup(tmp_path, state)
    with pytest.raises(storage.PublicationConflictError):
        storage.write_publication_record(tmp_path, p)
    for req in (replace(request(p), evidence_activation=None),
                replace(request(p), expected_manifest_digest=None)):
        with pytest.raises(RegistryServiceConflictError):
            publish_manifest_revision(tmp_path, req)
    if state != "active":
        with pytest.raises(storage.PublicationConflictError):
            storage.write_publication_record(tmp_path, p, evidence_activation=PROFILE)
        with pytest.raises(RegistryServiceConflictError):
            publish_manifest_revision(tmp_path, request(p))
    assert not storage.list_publication_ids(tmp_path)


def test_envelope(tmp_path: Path) -> None:
    _, p = setup(tmp_path)
    with pytest.raises(ValueError):
        replace(p, capabilities=())
    with pytest.raises(ValueError):
        replace(p, capabilities=("academic_observations", "points"))
    with pytest.raises(ValueError):
        replace(p, capabilities=("academic_observations", "academic_observations"))
    with pytest.raises(ValueError):
        replace(p, source_record=None)
    with pytest.raises(ValueError):
        replace(p, source_record=replace(SOURCE, contract_version=None))
    with pytest.raises(ValueError):
        replace(p, academic_work_registration_revision=None)
    contract = evidence_contract()
    reader = replace(contract.reader_support[0], reader_contract_version="scored_v1")
    with pytest.raises(ValueError):
        replace(PROFILE, publication_contracts=(replace(contract, reader_support=(reader,)),))
    with pytest.raises(storage.PublicationManifestIntegrityError):
        storage.write_publication_record(tmp_path, replace(p, manifest_digest="a"*64),
                                         evidence_activation=PROFILE)


@pytest.mark.parametrize("service", [True, False])
def test_registration_held(tmp_path: Path, service: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    anchor, p = setup(tmp_path)
    original = storage._write_exclusively
    blocked = []
    def overlap(path: Path, content: str, description: str) -> None:
        with pytest.raises(AcademicWorkRegistrationConflictError):
            save(tmp_path, replace(anchor, registration_revision=2, lifecycle="closed"),
                 expected_current_revision=1)
        blocked.append(True)
        original(path, content, description)
    monkeypatch.setattr(storage, "_write_exclusively", overlap)
    if service:
        p = publish_manifest_revision(tmp_path, request(p)).publication
    else:
        storage.write_publication_record(tmp_path, p, evidence_activation=PROFILE)
    assert blocked == [True]
    assert storage.verify_current_evidence(tmp_path, p, PROFILE) == anchor
    closed = replace(anchor, registration_revision=2, lifecycle="closed")
    save(tmp_path, closed, expected_current_revision=1)
    with pytest.raises(storage.PublicationConflictError):
        storage.verify_current_evidence(tmp_path, p, PROFILE, reviewed=anchor)
    assert storage.verify_current_evidence(tmp_path, p, PROFILE) == closed


def test_catalog_and_withdrawal(tmp_path: Path) -> None:
    _, p = setup(tmp_path)
    from tests.test_publication_storage import PUB2
    legacy = publication(tmp_path, ModuleWorkRef("portia", "c1", "support"), publication_id=PUB2)
    storage.write_publication_record(tmp_path, legacy)
    assert rebuild_academic_catalog(tmp_path).metadata.schema_version == 1
    first = publish_manifest_revision(tmp_path, request(p)).publication
    path, digest = prepare_manifest(tmp_path, WORK, 2)
    correction = replace(request(p), record_set_revision=2, manifest_path=path,
                         expected_manifest_digest=digest)
    second = supersede_manifest_revision(tmp_path, correction,
                                         expected_current_publication_id=first.publication_id).publication
    assert rebuild_academic_catalog(tmp_path).metadata.schema_version == 2
    assert [r.publication_id for r in query_publication_catalog(tmp_path) if r.is_current_selectable and r.publication_kind == "academic_evidence_set"] == [second.publication_id]
    with pytest.raises(storage.PublicationConflictError):
        storage.verify_current_evidence(tmp_path, first, PROFILE)
    withdraw_publication(tmp_path, PublicationWithdrawalRequest(second.publication_id, "synthetic"))
    with pytest.raises(RegistryServiceConflictError):
        supersede_manifest_revision(tmp_path, correction, expected_current_publication_id=first.publication_id)
    assert rebuild_academic_catalog(tmp_path).metadata.schema_version == 2
    assert [r.publication_id for r in query_publication_catalog(tmp_path) if r.is_current_selectable] == [PUB2]
    assert len(storage.list_publication_ids(tmp_path)) == 3


def test_cancel_reactivate(tmp_path: Path) -> None:
    anchor, p = setup(tmp_path)
    storage.write_publication_record(tmp_path, p, evidence_activation=PROFILE)
    save(tmp_path, replace(anchor, registration_revision=2, lifecycle="cancelled"),
         expected_current_revision=1)
    save(tmp_path, replace(anchor, registration_revision=3), expected_current_revision=2)
    with pytest.raises(storage.PublicationConflictError):
        storage.verify_current_evidence(tmp_path, p, PROFILE)
    with pytest.raises(RegistryServiceConflictError):
        publish_manifest_revision(tmp_path, request(p))
    withdraw_publication(tmp_path, PublicationWithdrawalRequest(p.publication_id, "synthetic"))

def test_discovery_and_fresh_verification(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from tests.cli.conftest import run_cli
    from pds_core.registry_audit import audit_academic_registry
    _, p = setup(tmp_path)
    storage.write_publication_record(tmp_path, p, evidence_activation=PROFILE)
    rebuild_academic_catalog(tmp_path)
    for entity in ("publications", "withdrawals"):
        code, output, errors = run_cli(tmp_path, "academic", "registry", "list", entity,
                                       "--publication-kind", "academic_evidence_set",
                                       "--format", "json", capsys=capsys)
        assert code == 0 and not errors
        assert (p.publication_id in output) == (entity == "publications")
    assert not any(f.severity == "error" for f in audit_academic_registry(tmp_path).findings)
    (tmp_path / p.manifest_path).write_bytes(b"changed")
    assert query_publication_catalog(tmp_path)[0].publication_id == p.publication_id
    with pytest.raises(storage.PublicationManifestIntegrityError):
        storage.verify_current_evidence(tmp_path, p, PROFILE)


def test_inconsistent_registration(tmp_path: Path) -> None:
    anchor, p = setup(tmp_path)
    changed = replace(anchor, registration_revision=2, source_records=())
    save(tmp_path, changed, expected_current_revision=1)
    with pytest.raises(storage.PublicationConflictError):
        storage.write_publication_record(tmp_path, replace(p, academic_work_registration_revision=2),
                                         evidence_activation=PROFILE)
    assert not storage.list_publication_ids(tmp_path)
