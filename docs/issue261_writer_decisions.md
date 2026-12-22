# Enrollment writer adoption — Core #261 candidate decision

[Writer matrix](issue261_writer_adoption.md) · [Initial failure](issue261_a4_claw.md) · [Candidate results submitted to Lab](https://github.com/Paper-Data-Suite/pds-synthetic-lab/issues/1#issuecomment-7936015440)

## Decision for producer owners

The candidate closes one demonstrated race. A roster-only commit can now require that no history path exists when it obtains the roster lock. A baseline can appear without changing either reviewed CSV token. Never infer absence from a roster token or from an unknown membership result.

Prefer Core's shared classroom workflow for a fresh teacher review. Discard any earlier producer preview when delegating. Revalidate workspace, class, year and return context afterwards. Existing classroom menu capability flags alone cannot establish that the installed writer has this fix. Until an accepted composition supplies the required semantics, disable the affected producer action with a reason. Do not silently call a legacy writer.

### Existing class, roster only

| Review state | Decision |
| --- | --- |
| Established and coherent | Use the public history-aware plan and matching commit below for an exact supported class and payload. Require an explicit year and confirmation. Do not translate an old roster-only preview into a new authorization. |
| History absent | The tested Core paths opt into the absence guard. An external adapter needing full reviewed scope must delegate for fresh review or refuse until Core can bind the missing witnesses. |
| History present but malformed, unreadable, pending or conflicted | Stop ordinary writes. Inspect the roster and history together. Use a separately reviewed recovery where supported. |
| No change, KEEP or cancel | No membership transition. KEEP does not authorize a metadata or roster repair. |
| Changed scope, candidate or history | Discard the plan. Reopen the class and review again. Do not automatically baseline, rebaseline or resubmit. |

The established-history functions in [pds_core.enrollment_history](https://github.com/Paper-Data-Suite/pds-core/blob/f565f3e58b78a5917e1f5c6f58a648d2e7452c16/pds_core/enrollment_history.py) are:

```python
review = plan_enrollment_import(workspace_root, class_id, school_year, candidate)
receipt = commit_enrollment_import(review, candidate, confirmed=True)

review = plan_enrollment_edit(workspace_root, class_id, school_year, change)
receipt = commit_enrollment_edit(review, change, confirmed=True)
```

Each pair is a separate workflow. Present the proposed change and obtain confirmation between calls. A changed student ID requires explicit identity resolution. Names alone cannot establish a transfer. Spelling, period or ordering changes must not create fictitious membership events.

On the candidate, commit_roster_import and commit_student_roster_edit accept the keyword-only argument `require_history_absent=True` alongside their existing reviewed tokens and confirmation requirements. The default remains false for compatibility. The guard runs under the existing roster lock before publication. Import raises RosterImportHistoryConflictError and the CLI reports `roster_import.history_conflict`. Student edits raise StudentRosterEditConflictError with reason `history_conflict`. Neither authorizes retry without review. The classroom handles established history separately. The roster-only CLI refuses a history path even if it is coherent.

**Limit.** The optional guard demonstrates absence at commit. It cannot establish historical absence at preview, detect deletion and recreation between observations, bind exact raw bytes or certify unchanged metadata. Canonical CSV tokens are insufficient for those claims. An adapter requiring those guarantees remains blocked. The next contract must bind the explicit workspace, class, year, incarnation, metadata digest, exact roster or absence, history state and head, and proposed payload. Revalidate the same witnesses under coordinated locks before mutation. Review outside locks, acquire the local year lock before the roster lock when both apply, never nest the roster lock or break a lock on contention. No distributed atomicity is claimed.

### Creation and paired writes

No producer-owned pair transaction is admitted by this batch. Refuse an unsupported pair before either publication, in either order. Keep all prior files, history, operation journals and unrelated work intact.

| Metadata | Roster | Required action |
| --- | --- | --- |
| Absent | Absent | Check for history or remnants. Stop on either. For a genuinely new class use separately supported class setup and a new roster review. |
| Present | Absent | Inspect identity and any history. Never auto-generate a replacement for a missing tracked roster. Only a separately authorized first enrollment may proceed after review. |
| Absent | Present | Stop and reconcile the orphan roster. Do not guess its year or incarnation. |
| Present | Present | Preserve identity. Separate a supported roster-only change from a requested metadata overwrite. Refuse a combined overwrite. |

ScoreForm #232 must cover metadata-first setup, generation and injected writer aliases. Quillan #432 must block unsupported roster-first creation and overwrite before writing, including staged saves. Never unlink a competing creator's file. Suite #74 must revalidate each class, honor KEEP, stop on a stale later class and report earlier completions individually. After interruption reopen in a fresh process, retain original evidence, and reconcile ownership before any cleanup. Do not infer rollback from an exception.

### Outcomes and activation

| Evidence | Teacher action |
| --- | --- |
| committed | Refresh current roster and membership from Core. |
| no_change or cancellation | Return without a new event. Distinguish cancellation from a rejected operation. |
| stale review, unavailable capability or unsupported pair | Explain the refusal and require a new review or supported setup. |
| history_uncertain or roster_uncertain | Stop. Inspect persisted state and pending evidence before choosing recovery. |
| roster_committed_history_uncertain | Report the roster as committed and history as unresolved. Do not repeat the roster operation. |
| Partial multi-class completion | Identify completed, uncertain and untouched classes separately. Reconcile before resuming. |

Activation order is Core contract agreement, exact artifact qualification, per-owner adapter qualification, mixed-version checks, then Suite composition review with Core #258 and Suite #75. Require the exact supported API and an approved artifact or capability contract. A version string, a callable with a matching name, or a caught TypeError cannot authorize fallback. Existing unguarded callers remain exposed. No new producer capability or release floor is declared here.

Still open are metadata/head/recreation races, raw-byte drift, interrupted writes and restart, restores, platform restrictions, additional producer routes, owner acceptance and both native installed compositions. The following evidence covers only the stated Claw source cases.

## Core #261 A4 candidate — Claw PASS, 12/12

[Approved scope](https://github.com/Paper-Data-Suite/pds-synthetic-lab/issues/1#issuecomment-7935560694) · [Core source](https://github.com/Paper-Data-Suite/pds-core/commit/f565f3e58b78a5917e1f5c6f58a648d2e7452c16) · [Lab runner](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/bde7b65aaca6985c5dcb677f3ae6360d6d853ca9/scripts/core261_a4.py)

The operator ran `core261-a4-batch-178f49543cb2e619` once on win-amd64 with approved measurement `b2ca4fdecd0f24034ea78f33c85c220b537421d285436dc0a0715d73ef020d6f`. Exit 0. Preserve this consumed batch and the [original failed batch](https://github.com/Paper-Data-Suite/pds-core/blob/f565f3e58b78a5917e1f5c6f58a648d2e7452c16/docs/issue261_a4_claw.md).

- Four untracked controls committed the reviewed removal.
- All four original race cases refused after baseline establishment. The post-baseline file snapshots stayed identical and both learners remained current with coherent history.
- Both opt-in services refused each of four additional conditions without changing the snapshot. The inaccessible case simulates denied inspection.
- Core reconstructed the Windows start SHA-256 `04ce50cddaa0877d5cc558ec17a48520cb5106f409b538d97254adc969cf8a0c` and end SHA-256 `f5edd375e5f5e569d1d2e199e978f90668511215ac7dafa28cef1f5f5ccdaed1` from the approved measurement, case order and operator results. The end hash matches the transcript exactly. The runner checked protected inventories before, during and after execution. Individual raw files remain in Lab custody on the Claw and were not independently inspected here.

| Case | Run ID | Result | Receipt SHA-256 |
| --- | --- | --- | --- |
| control-cli-import | core261-a4-2bad7199cdfcd4db | PASS | `ae4b882afa17eaeeba7b6dbad844a1857b9e46b665e8c984e62c5334b8ad104a` |
| control-cli-remove | core261-a4-78274983b2fed9a6 | PASS | `7e7f7b11bd284452f92de64e64c3afe885201a1cf280b933cb850922bb075c81` |
| control-menu-import | core261-a4-e6c6680327bb8d68 | PASS | `b52e3f42e6c774d042cf0f1aa6434eb1f2befc8d0aef01d0ee06359efde97c86` |
| control-menu-remove | core261-a4-5fc908cae730c4ea | PASS | `02b1ddb827176f606bca1024d6dc0b514d3684a01daade5e3ebfb0c1008a2966` |
| baseline-cli-import | core261-a4-11d3a9fd0ec51dbe | PASS | `d873de6f2af805e252c387dcd1c585593f7ab3015916e6d28d7643a921a4ec82` |
| baseline-cli-remove | core261-a4-7dcd28319c039a90 | PASS | `f11a28cd2900608a2537d06de5dafe861c8b3acc3332068d2eb1da4b009da169` |
| baseline-menu-import | core261-a4-7ace42f013c2c4fa | PASS | `25e4e7b90b0e461636cc10a647046a261e9b83f9755905d1a0b82afea728a24b` |
| baseline-menu-remove | core261-a4-5af67b8f7b87a9a5 | PASS | `92c551c229832fd23d66d57ee9b1c87056ba334cb9038d8ec1dc1904a99c70bd` |
| absence-baseline | core261-a4-9445fdd97250a86c | PASS | `e0a30e80ab6405bb064760c002e9ef935292c106eea06f7ab7507fd5c8a5099d` |
| absence-empty | core261-a4-eaf8547bd847801b | PASS | `e451e171cb79cefa501b87a27b0dcfbb2f03f79056cb1bd2d4b2259f56197e7d` |
| absence-file | core261-a4-3e74fc75e5f6e319 | PASS | `6e68c89af1d581332f624c1a6866593ec34259e1470f47fb9ad28badf61d88ab` |
| absence-inaccessible | core261-a4-018675ebd60faafc | PASS | `2588969c9fdb2641263fbb57e88088353cda95a167b2df7c3b3b0055f92fb339` |

This qualifies the source-level baseline race correction on the Claw only. Installed wheels, ARM64, other producers, pair operations and the broader review contract remain open.
