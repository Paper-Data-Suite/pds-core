"""Simulate a nonparticipating program for historical conflict witnesses."""
from pathlib import Path
from tempfile import TemporaryDirectory
from pds_core.rosters import Roster, write_roster
from pds_core.class_metadata import ClassMetadata, write_class_metadata


def external_roster(root: Path, roster: Roster) -> None:
    with TemporaryDirectory() as directory:
        path = Path(directory) / "external.csv"
        write_roster(path, roster)
        (root / "classes" / roster.class_id / "roster.csv").write_bytes(path.read_bytes())


def external_metadata(root: Path, metadata: ClassMetadata) -> None:
    with TemporaryDirectory() as directory:
        path = Path(directory) / "external.json"
        write_class_metadata(path, metadata)
        (root / "classes" / metadata.class_id / "class.json").write_bytes(path.read_bytes())
