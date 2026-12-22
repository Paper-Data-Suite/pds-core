# #257 · proposed joint fixture and decision sheet

For [Concord #189](https://github.com/Paper-Data-Suite/pds-concord/issues/189), [Meridian #131](https://github.com/Paper-Data-Suite/pds-meridian/issues/131) and [Suite #75](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/75). No agreed wire format, authority grant or activation yet.

## Source reconciliation

Core 87a30fcc0bc3498778a9e4de8fb1535e168d096b retains the [ADR](issue257_academic_evidence_adr.md) publication code. The catalog delta since #256 types the application ID check. Concord db0e6f1e7ed467e58818133780e3a358c74373b7 rejects evidence_only in academic_result_manifest_generation and declares a result contract in pds_publication. Meridian fede8ad16abc5270cdffdfe055dc35cb10ca8391 retains concord_academic_result_reader_v1 and the student subset check in publication_authorization. No change in those adapter and authorization paths since the ADR pin.

The proposed Core envelope is academic_evidence_set with exactly academic_observations, current active academic registration at publication, exact producer source reference and version, immutable record set revision and exact SHA-256 manifest binding. Require explicit support for the producer, source, manifest and reader versions together. Registration alone grants no read or grading rights.

## One fictional native scenario

Concord creates feedback-only work in synthetic class c1. Activity a1 is evidence-only. Artifact x1 for group g1 has a page and occurrence identified through native records. Student s1 is a confirmed author and separately a confirmed subject. Student s2 belongs to g1 with no confirmed individual attribution. Review and moderation permit instructional planning for s1. No score or rating exists. Use distinct cases for a confirmed subject who is not the author and an author who is not a subject. Concord should correct any impossible assumptions before fixture generation.

| Change from the control | Required observation |
|---|---|
| Exact reader, eligible review, explicit teacher grant for c1, s1, this publication and planning | Show only permitted evidence, source, role and review context. No gradebook mutation, score, rating, intervention or inferred enrollment. |
| Request s2 or infer authorship from subject or group | No individual claim. Agree whether a separately authorized group-only view is permitted. |
| Empty student request under a student-limited grant, wrong class, purpose, operation, producer or publication | Deny before reading private payload. Never widen an empty filter to all students. |
| Unknown reader or version, missing attribution lineage, wrong Activity, page or occurrence, superseded review, privacy restriction or moderation veto | Fail closed for affected use. Do not read producer storage around the reader. |
| Missing, cancelled, stale or foreign registration, empty or mixed capabilities | Reject canonical publication before writing. |
| Redirected or substituted manifest, one changed byte, unsupported digest | Refuse verification. Preserve prior records and report a bounded diagnostic. |
| Valid revision 2 supersedes 1, then withdrawal | Retain exact prior bytes. Confirm current selection, then exclusion. Never resurrect revision 1. Reject competing revision 2 or cross-series supersession. |
| Rebuild catalog with both existing kinds and the proposed kind | Match canonical selection, audit and CLI filters including withdrawals. Refuse unsupported schema or invalid canonical input without deleting canonical records. |

## Decisions and gates

1. Concord supplies exact native observation references, export allowlist, moderation precedence, privacy and unknown attribution behavior, reader and manifest version pair, and native positive/negative setup. Confirm #188 and #180–184 readiness.
2. Meridian supplies explicit operation and purpose identifiers, eligible role/status combinations, authorization tests and whole-assignment policy. Keep #132 grading eligibility separate.
3. Core requires owner approval before implementing. Update both CLI choices in cli_support/parser.py (387 and 402), all audit lock classifications, series validation, registration checks in service and storage, compatibility profiles and catalog schema together. Validate before publishing or selecting. Keep existing results and intervention behavior.
4. Characterize old readers with tests/witness_issue257_closed_reader.py against the pinned source. It alters a single vocabulary field in an isolated second control. ID listing itself calls load_publication_record before filtering. Both listings must fail, direct unrelated lookup must succeed and all bytes remain unchanged. This characterizes an unsupported input, not a Concord manifest.
5. Require separate native installed tests on both architectures, authenticated backup and separate restore, reader-first rollout across every installation and explicit Suite approval before first canonical write. Block rollback to older readers after new records exist. Never silently omit records or rewrite evidence to restore compatibility.
