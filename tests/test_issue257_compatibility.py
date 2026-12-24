"""Keep strict-reader witnesses and current result policy in routine regressions."""
from pathlib import Path

import pytest

from pds_core.academic_work_registration_storage import write_academic_work_registration
from pds_core.publication_storage import (
    PublicationConflictError, list_publication_records, write_publication_record,
)
from pds_core.registry_paths import publication_record_path
from pds_core.routing_models import ModuleWorkRef
from tests.test_publication_storage import PUB1, publication, registration
from tests.witness_issue257_closed_reader import (
    test_catalog_cannot_authorize_changed_manifest as test_catalog_cannot_authorize_changed_manifest,
    test_unknown_vocabulary_blocks_listing as test_unknown_vocabulary_blocks_listing,
)


@pytest.mark.parametrize("state", ["planned", "active", "closed", "cancelled"])
def test_current_results_lifecycle(tmp_path: Path, state: str) -> None:
    """Characterize existing result writes only. Evidence eligibility remains open."""
    work = ModuleWorkRef("quillan", "class_a", "essay")
    value = publication(tmp_path, work, kind="academic_result_set")
    write_academic_work_registration(
        tmp_path, registration(work, state), expected_current_revision=None,
    )
    if state == "cancelled":
        with pytest.raises(PublicationConflictError):
            write_publication_record(tmp_path, value)
        assert not publication_record_path(tmp_path, PUB1).exists()
        return
    write_publication_record(tmp_path, value)
    assert list_publication_records(tmp_path) == (value,)
