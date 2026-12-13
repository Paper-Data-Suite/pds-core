"""Internal versioned enrollment ledger records (issue #256).

Observations are not effective enrollment dates. This module validates record
material only; it does not authorize an observation or mutate the roster.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal, cast

from pds_core.identifiers import validate_identifier
from pds_core.school_years import validate_school_year

ABSENT_TOKEN = "roster-state-v1:absent"
_TOKEN = re.compile(r"roster-state-v1:(?:absent|sha256:[0-9a-f]{64})")
_DIGEST = re.compile(r"[0-9a-f]{64}")
MAX_RECORD_BYTES = 2 * 1024 * 1024
MAX_STUDENTS = 10000
MAX_RECORDS = 10000
RecordKind = Literal["baseline", "transition", "checkpoint", "rebaseline"]


class EnrollmentHistoryError(ValueError):
    """Invalid or contradictory enrollment history material."""


def _text(value: object) -> str:
    if type(value) is not str:
        raise EnrollmentHistoryError("Expected string.")
    return value


def _identifier(value: object) -> str:
    try:
        return validate_identifier(_text(value))
    except ValueError as error:
        raise EnrollmentHistoryError("Invalid enrollment identifier.") from error


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise EnrollmentHistoryError("Expected timezone-aware observation time.")
    return value.astimezone(timezone.utc)


def _parse_time(value: object) -> datetime:
    try:
        parsed = _utc(datetime.fromisoformat(_text(value)))
    except ValueError as error:
        raise EnrollmentHistoryError("Invalid timestamp.") from error
    if parsed.isoformat() != value:
        raise EnrollmentHistoryError("Timestamp must use canonical UTC ISO format.")
    return parsed


def _digest(value: object) -> str:
    result = _text(value)
    if not _DIGEST.fullmatch(result):
        raise EnrollmentHistoryError("Invalid record digest.")
    return result


def _token(value: object) -> str:
    result = _text(value)
    if not _TOKEN.fullmatch(result):
        raise EnrollmentHistoryError("Invalid roster state token.")
    return result


def _object(value: object, keys: set[str]) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != keys:
        raise EnrollmentHistoryError("Unexpected record fields.")
    return cast(dict[str, object], value)


@dataclass(frozen=True, slots=True)
class EnrollmentScope:
    class_id: str
    school_year: str
    class_created_at: datetime

    def __post_init__(self) -> None:
        _identifier(self.class_id)
        try:
            if validate_school_year(self.school_year) != self.school_year:
                raise ValueError("Noncanonical year.")
        except ValueError as error:
            raise EnrollmentHistoryError("Invalid enrollment school year.") from error
        object.__setattr__(self, "class_created_at", _utc(self.class_created_at))


@dataclass(frozen=True, slots=True)
class MembershipState:
    roster_token: str
    student_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        _token(self.roster_token)
        if type(self.student_ids) is not tuple or len(self.student_ids) > MAX_STUDENTS:
            raise EnrollmentHistoryError("Invalid membership collection.")
        for student_id in self.student_ids:
            _identifier(student_id)
        if tuple(sorted(set(self.student_ids))) != self.student_ids:
            raise EnrollmentHistoryError("Membership IDs must be sorted and unique.")
        if (self.roster_token == ABSENT_TOKEN) != (not self.student_ids):
            raise EnrollmentHistoryError("Roster presence and membership contradict.")


@dataclass(frozen=True, slots=True)
class EnrollmentRecord:
    scope: EnrollmentScope
    sequence: int
    operation_id: str
    observed_at: datetime
    kind: RecordKind
    previous_digest: str | None
    before: MembershipState | None
    after: MembershipState
    abandoned_digest: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.scope, EnrollmentScope):
            raise EnrollmentHistoryError("Invalid scope.")
        if type(self.sequence) is not int or not 0 <= self.sequence < MAX_RECORDS:
            raise EnrollmentHistoryError("Invalid sequence.")
        _identifier(self.operation_id)
        object.__setattr__(self, "observed_at", _utc(self.observed_at))
        if not isinstance(self.after, MembershipState):
            raise EnrollmentHistoryError("Invalid after-state.")
        if self.abandoned_digest is not None:
            _digest(self.abandoned_digest)
            if self.kind != "rebaseline":
                raise EnrollmentHistoryError("Only rebaseline may reference abandoned intent.")
        if self.kind == "baseline":
            if self.sequence != 0 or self.previous_digest is not None or self.before is not None:
                raise EnrollmentHistoryError("Baseline cannot have a predecessor.")
            return
        if self.kind not in ("transition", "checkpoint", "rebaseline"):
            raise EnrollmentHistoryError("Unknown record kind.")
        if self.sequence == 0 or not isinstance(self.before, MembershipState):
            raise EnrollmentHistoryError("Missing predecessor state.")
        _digest(self.previous_digest)
        if self.kind == "rebaseline":
            return
        if self.after.roster_token == ABSENT_TOKEN:
            raise EnrollmentHistoryError("Cannot certify deletion of canonical roster.")
        if self.before.roster_token == self.after.roster_token:
            raise EnrollmentHistoryError("Unchanged roster must not create a record.")
        changed = self.before.student_ids != self.after.student_ids
        if changed != (self.kind == "transition"):
            raise EnrollmentHistoryError("Record kind contradicts membership change.")

    @property
    def additions(self) -> tuple[str, ...]:
        if self.before is None or self.kind == "rebaseline":
            return ()
        return tuple(sorted(set(self.after.student_ids) - set(self.before.student_ids)))

    @property
    def removals(self) -> tuple[str, ...]:
        if self.before is None or self.kind == "rebaseline":
            return ()
        return tuple(sorted(set(self.before.student_ids) - set(self.after.student_ids)))


def _state_dict(state: MembershipState) -> dict[str, object]:
    return {"roster_token": state.roster_token, "student_ids": list(state.student_ids)}


def record_bytes(record: EnrollmentRecord) -> bytes:
    value = {
        "schema_version": 1,
        "record_type": "enrollment_history",
        "scope": {
            "class_id": record.scope.class_id,
            "school_year": record.scope.school_year,
            "class_created_at": record.scope.class_created_at.isoformat(),
        },
        "sequence": record.sequence,
        "operation_id": record.operation_id,
        "observed_at": record.observed_at.isoformat(),
        "kind": record.kind,
        "previous_digest": record.previous_digest,
        "before": None if record.before is None else _state_dict(record.before),
        "after": _state_dict(record.after),
        "abandoned_digest": record.abandoned_digest,
    }
    content = (json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8")
    if len(content) > MAX_RECORD_BYTES:
        raise EnrollmentHistoryError("Enrollment record exceeds size bound.")
    return content


def record_digest(record: EnrollmentRecord) -> str:
    return hashlib.sha256(record_bytes(record)).hexdigest()


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise EnrollmentHistoryError("Duplicate JSON field.")
        result[key] = value
    return result


def _read_state(value: object) -> MembershipState:
    fields = _object(value, {"roster_token", "student_ids"})
    ids = fields["student_ids"]
    if not isinstance(ids, list) or len(ids) > MAX_STUDENTS:
        raise EnrollmentHistoryError("Invalid membership array.")
    return MembershipState(_token(fields["roster_token"]),
                           tuple(_identifier(item) for item in ids))


def parse_record(content: bytes) -> EnrollmentRecord:
    if not isinstance(content, bytes) or len(content) > MAX_RECORD_BYTES:
        raise EnrollmentHistoryError("Invalid enrollment record size.")
    try:
        data = _object(json.loads(content.decode("utf-8"),
                                  object_pairs_hook=_unique_object),
                       {"schema_version", "record_type", "scope", "sequence",
                        "operation_id", "observed_at", "kind", "previous_digest",
                        "before", "after", "abandoned_digest"})
        if type(data["schema_version"]) is not int or data["schema_version"] != 1:
            raise EnrollmentHistoryError("Unsupported enrollment schema.")
        if data["record_type"] != "enrollment_history":
            raise EnrollmentHistoryError("Unexpected record type.")
        scope = _object(data["scope"], {"class_id", "school_year", "class_created_at"})
        sequence = data["sequence"]
        if type(sequence) is not int:
            raise EnrollmentHistoryError("Invalid sequence.")
        kind = _text(data["kind"])
        if kind not in ("baseline", "transition", "checkpoint", "rebaseline"):
            raise EnrollmentHistoryError("Unknown record kind.")
        record = EnrollmentRecord(
            EnrollmentScope(_identifier(scope["class_id"]), _text(scope["school_year"]),
                            _parse_time(scope["class_created_at"])),
            sequence, _identifier(data["operation_id"]), _parse_time(data["observed_at"]),
            cast(RecordKind, kind),
            None if data["previous_digest"] is None else _digest(data["previous_digest"]),
            None if data["before"] is None else _read_state(data["before"]),
            _read_state(data["after"]),
            None if data["abandoned_digest"] is None else _digest(data["abandoned_digest"]),
        )
        if record_bytes(record) != content:
            raise EnrollmentHistoryError("Noncanonical enrollment record bytes.")
        return record
    except (ValueError, TypeError, UnicodeError, RecursionError) as error:
        raise EnrollmentHistoryError("Invalid enrollment history record.") from error


def validate_chain(records: tuple[EnrollmentRecord, ...]) -> None:
    """Validate exact contiguous finalized records, not current roster authority."""
    if not records or len(records) > MAX_RECORDS:
        raise EnrollmentHistoryError("Missing or oversized enrollment chain.")
    first = records[0]
    if first.kind != "baseline":
        raise EnrollmentHistoryError("Chain must begin with baseline.")
    operations: set[str] = set()
    previous: EnrollmentRecord | None = None
    for sequence, record in enumerate(records):
        if record.scope != first.scope or record.sequence != sequence:
            raise EnrollmentHistoryError("Scope or sequence mismatch.")
        if record.operation_id in operations:
            raise EnrollmentHistoryError("Duplicate enrollment operation.")
        operations.add(record.operation_id)
        if previous is not None and (
            record.kind == "baseline"
            or record.previous_digest != record_digest(previous)
            or record.before != previous.after
        ):
            raise EnrollmentHistoryError("Broken enrollment predecessor.")
        previous = record
