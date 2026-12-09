"""Synthetic enrollment record validation; no workspace or real student data."""
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from pds_core._enrollment_history import (
    ABSENT_TOKEN,
    EnrollmentHistoryError,
    EnrollmentRecord,
    EnrollmentScope,
    MembershipState,
    parse_record,
    record_bytes,
    record_digest,
    validate_chain,
)

NOW = datetime(2026, 9, 1, tzinfo=timezone.utc)
SCOPE = EnrollmentScope("sample_class", "2026-2027", NOW)


def state(ids: tuple[str, ...], marker: str = "a") -> MembershipState:
    return MembershipState("roster-state-v1:sha256:" + marker * 64, ids)


def baseline() -> EnrollmentRecord:
    return EnrollmentRecord(SCOPE, 0, "op0", NOW, "baseline", None, None,
                            state(("s1", "s2")))


def test_observation_drop_readd_and_checkpoint() -> None:
    start = baseline()
    drop = EnrollmentRecord(SCOPE, 1, "op1", NOW, "transition",
                            record_digest(start), start.after, state(("s1",), "b"))
    checkpoint = EnrollmentRecord(SCOPE, 2, "op2", NOW, "checkpoint",
                                  record_digest(drop), drop.after, state(("s1",), "c"))
    readd = EnrollmentRecord(SCOPE, 3, "op3", NOW, "transition",
                             record_digest(checkpoint), checkpoint.after,
                             state(("s1", "s2"), "d"))
    chain = (start, drop, checkpoint, readd)
    validate_chain(tuple(parse_record(record_bytes(item)) for item in chain))
    assert start.additions == ()
    assert drop.removals == ("s2",)
    assert checkpoint.additions == checkpoint.removals == ()
    assert readd.additions == ("s2",)


def test_empty_before_first_enrollment() -> None:
    empty = replace(baseline(), after=MembershipState(ABSENT_TOKEN, ()))
    first = EnrollmentRecord(SCOPE, 1, "op1", NOW, "transition",
                             record_digest(empty), empty.after, state(("s1",)))
    validate_chain((empty, first))
    assert first.additions == ("s1",)


@pytest.mark.parametrize("ids", [("s2", "s1"), ("s1", "s1"), ("../s1",), ()])
def test_invalid_membership(ids: tuple[str, ...]) -> None:
    with pytest.raises(EnrollmentHistoryError):
        state(ids)


def test_reject_wrong_scope_fork_and_repeated_operation() -> None:
    start = baseline()
    drop = EnrollmentRecord(SCOPE, 1, "op1", NOW, "transition",
                            record_digest(start), start.after, state(("s1",), "b"))
    for bad in (
        replace(drop, scope=replace(SCOPE, school_year="2027-2028")),
        replace(drop, previous_digest="0" * 64),
        replace(drop, operation_id=start.operation_id),
        replace(drop, sequence=2),
        replace(drop, before=state(("s1", "s3"))),
    ):
        with pytest.raises(EnrollmentHistoryError):
            validate_chain((start, bad))


def test_noop_and_false_checkpoint_rejected() -> None:
    start = baseline()
    with pytest.raises(EnrollmentHistoryError):
        EnrollmentRecord(SCOPE, 1, "op1", NOW, "checkpoint",
                         record_digest(start), start.after, start.after)
    with pytest.raises(EnrollmentHistoryError):
        EnrollmentRecord(SCOPE, 1, "op1", NOW, "checkpoint",
                         record_digest(start), start.after, state(("s1",), "b"))


def test_strict_wire_format() -> None:
    wire = record_bytes(baseline())
    for invalid in (
        wire.replace(b'"schema_version":1', b'"schema_version":true'),
        wire.replace(b'"sequence":0', b'"sequence":0,"sequence":0'),
        wire.replace(b'"schema_version":1', b'"schema_version":2'),
        wire + b" ",
        wire.replace(b'"operation_id":"op0"', b'"operation_id":"../op0"'),
    ):
        with pytest.raises(EnrollmentHistoryError):
            parse_record(invalid)
