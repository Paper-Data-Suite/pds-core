"""Characterize the old closed vocabulary only, outside normal test collection."""
import json
from pathlib import Path

import pytest

from pds_core.publication_records import publication_record_to_dict
from pds_core.publication_storage import (
    PublicationReadError,
    list_publication_ids,
    list_publication_records,
    load_publication_record,
    write_publication_record,
)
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
    assert before == {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
