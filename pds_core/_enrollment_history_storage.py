"""Private enrollment history filesystem operations for issue #256.

Writers require the caller to hold the canonical roster lock and establish
scope and write provenance. These primitives alone do not certify membership.
They never replace a finalized record or automatically resolve a preparation.
"""
from __future__ import annotations

import os
import re
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pds_core._enrollment_history import (
    MAX_RECORD_BYTES,
    MAX_RECORDS,
    EnrollmentHistoryError,
    EnrollmentRecord,
    EnrollmentScope,
    parse_record,
    record_bytes,
    record_digest,
    validate_chain,
)
from pds_core.routes import class_dir
from pds_core.identifiers import validate_identifier

_HISTORY_DIRECTORY = "enrollment_history"
_PENDING = "pending.json"
_ABANDONED = re.compile(r"abandoned-[0-9a-f]{64}\.json")
_FINAL = re.compile(r"[0-9]{5}-[0-9a-f]{64}\.json")
_MAX_LEDGER_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class HistoryInventory:
    records: tuple[EnrollmentRecord, ...] = ()
    pending: EnrollmentRecord | None = None
    abandoned: tuple[EnrollmentRecord, ...] = ()

    @property
    def head(self) -> EnrollmentRecord | None:
        return self.records[-1] if self.records else None

    @property
    def pending_matches_finalized(self) -> bool:
        return self.pending is not None and self.pending == self.head

    @property
    def pending_abandoned_by_head(self) -> bool:
        return (self.pending is not None and self.head is not None
                and self.head.kind == "rebaseline"
                and self.head.abandoned_digest == record_digest(self.pending)
                and self.pending in self.abandoned)


def _status(path: Path) -> os.stat_result | None:
    try:
        value = path.lstat()
    except FileNotFoundError:
        return None
    except OSError as error:
        raise EnrollmentHistoryError("Cannot inspect enrollment path.") from error
    if stat.S_ISLNK(value.st_mode) or (
        getattr(value, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    ):
        raise EnrollmentHistoryError("Redirected enrollment path is unsupported.")
    return value


def _directory(path: Path, *, required: bool) -> bool:
    value = _status(path)
    if value is None:
        if required:
            raise EnrollmentHistoryError("Enrollment directory ancestor is missing.")
        return False
    if not stat.S_ISDIR(value.st_mode):
        raise EnrollmentHistoryError("Enrollment directory is not a directory.")
    return True


def _history_path(root: str | Path, scope: EnrollmentScope) -> Path:
    workspace = Path(root).absolute()
    target = class_dir(workspace, scope.class_id)
    _directory(workspace, required=True)
    _directory(target.parent, required=True)
    _directory(target, required=True)
    return target / _HISTORY_DIRECTORY


def _final_name(record: EnrollmentRecord) -> str:
    return f"{record.sequence:05d}-{record_digest(record)}.json"


def _read(path: Path) -> bytes:
    value = _status(path)
    if value is None or not stat.S_ISREG(value.st_mode):
        raise EnrollmentHistoryError("Enrollment record is missing or not a regular file.")
    if value.st_size > MAX_RECORD_BYTES:
        raise EnrollmentHistoryError("Enrollment record exceeds size bound.")
    try:
        with path.open("rb") as handle:
            content = handle.read(MAX_RECORD_BYTES + 1)
    except OSError as error:
        raise EnrollmentHistoryError("Cannot read enrollment record.") from error
    if len(content) != value.st_size or len(content) > MAX_RECORD_BYTES:
        raise EnrollmentHistoryError("Enrollment record changed or exceeds size bound.")
    return content


def _entries(directory: Path) -> tuple[str, ...]:
    names: list[str] = []
    try:
        with os.scandir(directory) as scan:
            for entry in scan:
                if len(names) >= 2 * MAX_RECORDS + 1:
                    raise EnrollmentHistoryError("Enrollment entry count exceeds bound.")
                if (entry.name != _PENDING and not _FINAL.fullmatch(entry.name)
                        and not _ABANDONED.fullmatch(entry.name)):
                    raise EnrollmentHistoryError("Unexpected enrollment directory entry.")
                names.append(entry.name)
    except OSError as error:
        raise EnrollmentHistoryError("Cannot enumerate enrollment history.") from error
    return tuple(sorted(names))


def read_history(root: str | Path, scope: EnrollmentScope) -> HistoryInventory:
    """Read finalized records and preparations; no filesystem mutation."""
    path = _history_path(root, scope)
    if not _directory(path, required=False):
        return HistoryInventory()
    names = _entries(path)
    records: list[EnrollmentRecord] = []
    pending: EnrollmentRecord | None = None
    abandoned: dict[str, EnrollmentRecord] = {}
    total_bytes = 0
    for name in names:
        content = _read(path / name)
        total_bytes += len(content)
        if total_bytes > _MAX_LEDGER_BYTES:
            raise EnrollmentHistoryError("Enrollment history exceeds total size bound.")
        record = parse_record(content)
        if record.scope != scope:
            raise EnrollmentHistoryError("Enrollment scope does not match requested class.")
        if name == _PENDING:
            pending = record
        elif _ABANDONED.fullmatch(name):
            digest = record_digest(record)
            if name != f"abandoned-{digest}.json":
                raise EnrollmentHistoryError("Abandoned intent filename digest mismatch.")
            abandoned[digest] = record
        else:
            if name != _final_name(record):
                raise EnrollmentHistoryError("Enrollment record filename digest mismatch.")
            records.append(record)
    chain = tuple(records)
    if chain:
        validate_chain(chain)
    referenced: set[str] = set()
    for index, record in enumerate(chain):
        abandoned_digest = record.abandoned_digest
        if abandoned_digest is not None:
            prior = abandoned.get(abandoned_digest)
            if prior is None or abandoned_digest in referenced or prior.kind not in ("transition", "checkpoint"):
                raise EnrollmentHistoryError("Missing or invalid abandoned intent evidence.")
            validate_chain((*chain[:index], prior))
            referenced.add(abandoned_digest)
    if pending is not None:
        if not chain:
            raise EnrollmentHistoryError("Preparation lacks a finalized baseline.")
        pending_digest = record_digest(pending)
        if pending != chain[-1] and pending_digest != chain[-1].abandoned_digest:
            validate_chain((*chain, pending))
            # An archive may be staged before recovery record publication.
            if pending_digest in abandoned:
                referenced.add(pending_digest)
    if referenced != set(abandoned):
        raise EnrollmentHistoryError("Unreferenced abandoned intent evidence.")
    # Detect observed changes in directory membership during enumeration.
    if _entries(path) != names:
        raise EnrollmentHistoryError("Enrollment inventory changed during read.")
    return HistoryInventory(chain, pending, tuple(abandoned[key] for key in sorted(abandoned)))


def _sync_directory(path: Path) -> None:
    # Windows has no portable directory fsync via this interface.
    if os.name == "nt":
        return
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _publish(path: Path, content: bytes) -> None:
    """Stage and publish a complete file without replacing an existing name."""
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=path.parent, prefix=".enrollment-", suffix=".tmp",
            delete=False,
        ) as handle:
            temporary = Path(handle.name)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        # Like Core guarded class creation, unsupported hard links fail closed.
        os.link(temporary, path)
        _sync_directory(path.parent)
    except OSError as error:
        raise EnrollmentHistoryError(
            "Enrollment publication did not complete normally; inspect state before retry."
        ) from error
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError as error:
                raise EnrollmentHistoryError(
                    "Enrollment staging cleanup failed; inspect state before retry."
                ) from error


def write_baseline_locked(root: str | Path, record: EnrollmentRecord) -> None:
    """Publish an explicitly reviewed baseline under caller-held roster lock."""
    if record.kind != "baseline":
        raise EnrollmentHistoryError("Expected an enrollment baseline.")
    if read_history(root, record.scope) != HistoryInventory():
        raise EnrollmentHistoryError("Enrollment history already exists.")
    path = _history_path(root, record.scope)
    try:
        path.mkdir(exist_ok=True)
        _directory(path, required=True)
        _sync_directory(path.parent)
    except OSError as error:
        raise EnrollmentHistoryError("Cannot establish enrollment directory.") from error
    if _entries(path):
        raise EnrollmentHistoryError("Enrollment directory is not empty.")
    _publish(path / _final_name(record), record_bytes(record))
    if read_history(root, record.scope) != HistoryInventory((record,)):
        raise EnrollmentHistoryError("Enrollment baseline verification failed.")


def prepare_transition_locked(root: str | Path, record: EnrollmentRecord) -> None:
    """Persist exact proposed record before CSV replacement, not certification."""
    history = read_history(root, record.scope)
    if record.kind not in ("transition", "checkpoint"):
        raise EnrollmentHistoryError("Expected ordinary transition or checkpoint.")
    if not history.records or history.pending is not None:
        raise EnrollmentHistoryError("Enrollment baseline absent or recovery required.")
    validate_chain((*history.records, record))
    content = record_bytes(record)
    # Reserve capacity for the transient coexistence of pending and final files.
    if sum(len(record_bytes(item)) for item in (*history.records, *history.abandoned)) + 2 * len(content) > _MAX_LEDGER_BYTES:
        raise EnrollmentHistoryError("Enrollment history capacity exhausted.")
    path = _history_path(root, record.scope)
    _publish(path / _PENDING, content)
    if read_history(root, record.scope) != HistoryInventory(history.records, record, history.abandoned):
        raise EnrollmentHistoryError("Enrollment preparation verification failed.")


def finalize_live_transition_locked(
    root: str | Path, record: EnrollmentRecord,
) -> None:
    """Finalize only after the live caller has verified its own CSV replacement.

    Never call this function to recover an interrupted preparation solely from
    matching observed roster bytes. B2 must enforce caller provenance.
    """
    history = read_history(root, record.scope)
    if history.pending != record or history.pending_matches_finalized:
        raise EnrollmentHistoryError("Expected unfinalized exact live preparation.")
    validate_chain((*history.records, record))
    path = _history_path(root, record.scope)
    _publish(path / _final_name(record), record_bytes(record))
    expected = HistoryInventory((*history.records, record), record, history.abandoned)
    if read_history(root, record.scope) != expected:
        raise EnrollmentHistoryError("Enrollment finalization verification failed.")
    cleanup_finalized_preparation_locked(root, record)


def cleanup_finalized_preparation_locked(
    root: str | Path, record: EnrollmentRecord,
) -> None:
    """Remove only an exact preparation already represented by finalized head."""
    history = read_history(root, record.scope)
    if history.pending != record or not history.pending_matches_finalized:
        raise EnrollmentHistoryError("Preparation is not represented by finalized head.")
    path = _history_path(root, record.scope)
    try:
        (path / _PENDING).unlink()
        _sync_directory(path)
    except OSError as error:
        raise EnrollmentHistoryError("Finalized preparation cleanup incomplete.") from error
    if read_history(root, record.scope) != HistoryInventory(history.records, abandoned=history.abandoned):
        raise EnrollmentHistoryError("Enrollment cleanup verification failed.")

def rebaseline_locked(root: str | Path, record: EnrollmentRecord) -> None:
    """Append reviewed observation; preserve ambiguous preparation as evidence.

    No recovery record certifies a transition across the observation gap.
    Caller must hold roster lock and validate exact reviewed canonical scope.
    """
    history = read_history(root, record.scope)
    if record.kind != "rebaseline" or history.head is None:
        raise EnrollmentHistoryError("Expected recovery baseline with prior history.")
    if history.pending_matches_finalized or history.pending_abandoned_by_head:
        raise EnrollmentHistoryError("Resolve already represented preparation first.")
    pending = history.pending
    digest = None if pending is None else record_digest(pending)
    if record.abandoned_digest != digest:
        raise EnrollmentHistoryError("Recovery record does not bind exact pending evidence.")
    validate_chain((*history.records, record))
    content = record_bytes(record)
    material = (*history.records, *history.abandoned)
    extra = 0 if pending is None else len(record_bytes(pending))
    # Pending and a new archive can coexist until the recovery is finalized.
    if sum(len(record_bytes(item)) for item in material) + len(content) + 2 * extra > _MAX_LEDGER_BYTES:
        raise EnrollmentHistoryError("Enrollment history capacity exhausted.")
    path = _history_path(root, record.scope)
    archived = history.abandoned
    if pending is not None and pending not in archived:
        _publish(path / f"abandoned-{digest}.json", record_bytes(pending))
        archived = tuple(sorted((*archived, pending), key=record_digest))
    if read_history(root, record.scope) != HistoryInventory(history.records, pending, archived):
        raise EnrollmentHistoryError("Abandoned evidence verification failed.")
    _publish(path / _final_name(record), content)
    if read_history(root, record.scope) != HistoryInventory((*history.records, record), pending, archived):
        raise EnrollmentHistoryError("Recovery baseline verification failed.")
    if pending is not None:
        cleanup_abandoned_preparation_locked(root, record)


def cleanup_abandoned_preparation_locked(root: str | Path, record: EnrollmentRecord) -> None:
    """Clear only a pending record preserved and bound by an exact rebaseline."""
    history = read_history(root, record.scope)
    if history.head != record or not history.pending_abandoned_by_head:
        raise EnrollmentHistoryError("Preparation is not bound to a reviewed recovery baseline.")
    path = _history_path(root, record.scope)
    try:
        (path / _PENDING).unlink()
        _sync_directory(path)
    except OSError as error:
        raise EnrollmentHistoryError("Recovery preparation cleanup incomplete.") from error
    if read_history(root, record.scope) != HistoryInventory(history.records, abandoned=history.abandoned):
        raise EnrollmentHistoryError("Recovery cleanup verification failed.")

def require_history_absent_locked(root: str | Path, class_id: str) -> None:
    """Require a verifiably absent ledger while holding the roster writer lock."""
    workspace = Path(root).absolute()
    target = class_dir(workspace, class_id)
    for directory in (workspace, target.parent, target):
        _directory(directory, required=True)
    if _status(target / _HISTORY_DIRECTORY) is not None:
        raise EnrollmentHistoryError("Enrollment history is present.")


def history_path_present(root: str | Path, class_id: str) -> bool:
    """Detect ledger presence (including invalid entries); never follow links."""
    validate_identifier(class_id, "class_id")
    path = class_dir(root, class_id) / _HISTORY_DIRECTORY
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    except OSError as error:
        raise EnrollmentHistoryError("Cannot inspect enrollment history presence.") from error
    return True
