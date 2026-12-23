# #257 · proposed joint fixture and decision sheet

For [Concord #189](https://github.com/Paper-Data-Suite/pds-concord/issues/189), [Meridian #131](https://github.com/Paper-Data-Suite/pds-meridian/issues/131) and [Suite #75](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/75). No agreed wire format, authority grant or activation yet.

## Core findings on 2026-12-23

All three [reader controls](../tests/witness_issue257_closed_reader.py) passed separately on 8bca7cf, Windows AMD64, Python 3.14.1. Unknown kind and unknown capability each blocked ID and record enumeration. Exact unrelated lookup remained readable. Audit rejected the invalid source and failed rebuild preserved the prior catalog and files. Replacing one manifest byte left lookup readable but failed verification and digest audit. A catalog hit cannot establish integrity.

[Routine regressions](../tests/test_issue257_compatibility.py) now include these cases and four persisted result controls. Planned, active and closed current registrations accepted existing results. Cancelled refused with no publication. These observations cannot select a lifecycle policy for evidence. Branch suite 3,940 passed, 24 platform skips. Ruff and strict mypy passed.

### Implementation sequence after agreement

1. Freeze positive and refusal examples with Concord and Meridian, including correction, withdrawal and authorization change between preview and use. Record separate publication and consumption lifecycle decisions in the ADR. Until approved, keep all canonical writers closed to new vocabulary.
2. Land reader support first. Exercise exact lookup, both enumeration paths, revision chains, withdrawals, registration revision checks, audit, CLI filters, catalog rebuild and canonical versus catalog selection. Require identical selected IDs after a valid rebuild. Treat a failed rebuild as a stop even when old results remain queryable.
3. Before use, reopen the exact canonical revision, check current withdrawal and registration state, verify manifest bytes and require native reader validation plus a current purpose-specific grant. A mismatch at any stage invalidates the preview. Test native denials independently from malformed records.
4. Enable writes only after every reader sharing the workspace is compatible. On rollout failure stop publication, preserve evidence and use a compatible reader. No in-place downgrade or automatic catalog repair.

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

The [Concord six-group Lab receipt](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/3f3477619533e6680a832a232a98706556fbac40/manifests/verified/concord6groups-365ea8e2b7199a9f.json) covers a Windows AMD64 fixture with 29 memberships, six two-page packets, six returned pages and no scores. It does not establish an evidence-only orientation, usable written observation, moderation, publication or consumer authorization. Request a new producer-owned derivative or fresh scenario using synthetic inputs. Never relabel the seal. Keep the small c1 scenario as logical expectations rather than a claim about that fixture's IDs.

| Independent variation | Acceptance boundary and owner |
|---|---|
| Same display name, different stable IDs | Concord #181 preserves selected author and subject through preview and receipt. Meridian denies the other identity. |
| Two occurrences on one route, identical bytes versus new version | Concord #182 must resolve the exact occurrence and preserve alternatives. Neither timestamp nor identical content proves selection. Reopen on changed source version. |
| Distinct observation versus correction, superseded moderation | Concord #183 supplies explicit lineage and permitted use. Never choose a latest, highest or averaged score. |
| Interrupted producer commit before or after durable publication | Concord #180 and #184 distinguish cancellation, committed receipt and uncertain save. Preserve evidence, reopen and reconcile before retry. |
| Registration lifecycle or teacher authorization changes after preview | Reject stale use even when manifest bytes are unchanged. Independently test planned, active, closed and cancelled. Record unresolved planned and closed policy before running those assertions. |
| Existing reader encounters unsupported kind or capability | Both listings refuse, audit reports invalid canonical input and a failed rebuild preserves the previous catalog and all source bytes. A readable prior projection cannot override failure. |
| Manifest changes by one byte with a still-readable canonical record | Read-only catalog and exact lookup still identify the record. Manifest verification and digest audit must fail without repairs. |

The final two variations use existing intervention controls only. They neither model Concord data nor authorize a new contract. Keep authorization tests separate from producer schema validation and enrollment queries.

### Joint sign-off sequence

1. Concord supplies exact native observation references, export allowlist, moderation precedence, privacy and unknown attribution behavior, reader and manifest version pair, and native positive/negative setup. Confirm #188 and #180–184 readiness.
2. Meridian supplies explicit operation and purpose identifiers, eligible role/status combinations, authorization tests and whole-assignment policy. Keep #132 grading eligibility separate.
3. Core requires owner approval before implementing. Update both CLI choices in cli_support/parser.py (387 and 402), all audit lock classifications, series validation, registration checks in service and storage, compatibility profiles and catalog schema together. Validate before publishing or selecting. Keep existing results and intervention behavior.
4. Characterize old readers with tests/witness_issue257_closed_reader.py against the pinned source. It alters a single vocabulary field in an isolated second control. ID listing itself calls load_publication_record before filtering. Both listings must fail, direct unrelated lookup must succeed and all bytes remain unchanged. This characterizes an unsupported input, not a Concord manifest.
5. Require separate native installed tests on both architectures, authenticated backup and separate restore, reader-first rollout across every installation and explicit Suite approval before first canonical write. Block rollback to older readers after new records exist. Never silently omit records or rewrite evidence to restore compatibility.
