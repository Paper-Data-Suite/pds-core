# #261 B1 · exact review for an existing active class

[Amended request and node identities](issue261_b1r2_request.json) · [Original request retained](issue261_b1_request.json) · [Pair decisions](issue261_writer_decisions.md) · [Register](core_development_register.md)

## B1-R2 source follow-up

In response to [review 7972915536](https://github.com/Paper-Data-Suite/pds-core/issues/261#issuecomment-7972915536), all twelve tracked and untracked publication cases now use literal CRLF CSV expectations independent of Core serialization. Compare current rows, proposed rows, ordered headers, saved bytes and reopened values. Require a stale refusal even if a changed edit happens to produce the same rows. The 71 candidate IDs include all 53 original IDs. Preserve the original B1 and A4 identities. No old approval transfers.

The original wrapper could count an uncertain exception as refusal. Capture stdout and exceptions from the new classified node at 878d18a416e4950df352c5cf201b5ab42d51ffb0. Only refused with an unchanged snapshot passes. Preserve stale_commit, uncertain with typed outcome, unexpected returns, inventory drift and harness errors as distinct failures. Never classify an unobserved outcome by snapshot alone.

Source audit found a window after preparation where canonical comparison could conceal a raw change. B1-R2 rechecks class files between locks and checks exact year, metadata and CSV bytes around tracked preparation and before finalization. A drift after preparation retains pending evidence without calling the roster writer. A mismatch after replacement leaves history unresolved and must block ordinary saves and unverified cleanup. Untracked readback rechecks absence through the final observation. These are local checkpoints, with no atomicity against nonparticipating writers. Legacy #256 callers omit the new private checks. Reserved device names and a leading BOM in the first header are refused to prevent ambiguous targets or silent header loss.

Source candidate only. Require an independently qualified artifact plus `pds_core.reviewed_roster.REVIEWED_ROSTER_VERSION == 1` and the following interfaces before enabling an adapter. No current release or managed composition meets this gate.

```python
from pds_core.reviewed_roster import plan_reviewed_roster, commit_reviewed_roster

review = plan_reviewed_roster(root, class_id, year, proposal)
# Display review.current and review.preview.candidate, including ordered columns
# and rows. Show row_order_changed and columns_changed alongside row deltas.
# After explicit teacher confirmation, supply the current selection and proposal.
receipt = commit_reviewed_roster(
    review, root, class_id, year, proposal, confirmed=confirmed,
)
```

Use `review.would_write` for the change decision. An empty additions, removals and changes list can still mean a different row or column order. Show both orders and obtain explicit confirmation for a changed token. A tracked reorder records a checkpoint with no membership delta. The row flag compares retained IDs only. Discard previews from builds lacking these fields.

Pass a validated in-memory Roster or StudentRosterChange. For a file import, the adapter owns safe source access, binding the reviewed input file and rereading it before commit. Core binds the proposed records, columns and order. A full replacement containing both additions and removals is unsupported in v1 because it may conceal an ID correction. Resolve identities explicitly before any separate action. Never split a refused request automatically. KEEP bypasses commit. Keep the frozen plan in-process and discard it on context changes. It is neither an authorization credential nor a restart token.

Require exclusive local administration against external tools, older writers and restore. Core checks an explicit canonical active workspace, year state bytes, metadata bytes and created_at, directory and metadata file identities, raw and canonical roster bytes, and absence or coherent history with its head. Review outside locks. Commit takes local year then roster once, re-plans, compares and publishes. The tracked path reuses #256 preparation, roster replacement, finalization and cleanup. An untracked change replaces only roster.csv and checks readback. No implicit baseline. Neither existence checks nor file IDs prove that an identical state was never restored between observations. No distributed or adversarial filesystem race guarantee.

Only regular files on independently verified local non-sync storage are in scope. Refuse UNC, redirects, reparse tags including Cloud Files, offline/recall attributes, hard-linked files and unverifiable identity. A clear attribute mask alone cannot establish non-sync custody. Do not hydrate files. Ask the teacher to stop and use an approved local workspace or seek support. Simulation does not qualify a provider. Existing #256 reads and legacy writes retain their own limits.

Both metadata and roster must already exist. Refuse first enrollment, creation and paired overwrite here in either order, including one missing object, remnants or existing history. Separate setup remains subject to the [writer decisions](issue261_writer_decisions.md). No raw locks, fallback, automatic retry or repair. No CLI or menu migration claimed.

| Signal | Action |
|---|---|
| RosterReceipt.outcome committed, no_change, cancelled | Refresh on success. No change and cancellation add no record. A cancelled receipt carries only the reviewed head. |
| RosterReviewError.reason scope, stale, busy | Stop, refresh selection and review again. Never break locks. |
| custody, unavailable, unsupported, identity | Verify local custody, class completeness, input and identity. Inaccessible or malformed evidence cannot authorize an absent-history save. |
| pending, conflict | Inspect canonical state and history together. Preserve both. |
| EnrollmentCommitError.outcome history_uncertain, roster_uncertain, roster_committed_history_uncertain | Apply the [recovery contract](enrollment_history_contract.md). Reopen in a fresh process, retain evidence, inspect current presence separately. Only explicitly confirmed eligible cleanup may remove an already finalized preparation. Never replay an uncertain save. |

## Independent Lab request

Use a separate measured controller derived from the A4 governance on Lab #1. No authorization is conveyed by this document. Authenticate raw Git trees and blobs from the request, controller and manifest SHA-256, exact native interpreter and dependency inventories before import. Reject altered node IDs, plugins, imports outside authenticated roots, missing markers, reparse ancestry, aliases, sync overlap, inherited configuration and unowned paths. Require explicit guarded Lab and empty guard workspace, per-node fresh marked scratch, isolated working directory, profile, caches, temp and source. Only native fictional setup via prepare under the node's tmp_path. No #260 seed mutation, builds, installs or hosted jobs.

1. On Claw, independently admit the single characterization node on its prior tree. CRLF to LF must retain the semantic token. Record whether the old commit replaced the intervening bytes and advanced the ledger. Preserve any failed assertion as failure. No expected-failure waiver, no replay. Review before advancing.
2. For separately approved candidate batches on Claw and Surface, run exactly the listed pytest IDs once per platform under the Lab runner. Refusals, cancellation and no-op preserve the entire post-intervention snapshot. Lock intervention preserves the new coherent baseline. Adds and drops change only intended membership, spelling, ordering and period edits produce only checkpoints when tracked. Untracked saves leave history absent. Check native membership and unchanged earlier bytes. Inject failures at preparation, replacement, finalization and cleanup as specified in the tests. Keep uncertain evidence. The cleanup test reopens through services in-process. Independent fresh-process recovery and installed coverage remain separate gates.
3. Verify official, sealed, prior run and source inventories before, between and after cases. Stop on drift or failure. Preserve complete raw evidence in Lab custody. Return nonpersonal command, native platform, tool, fixture and run identities, expected/observed outcomes, write deltas and per-case plus batch SHA-256 receipts. Require new IDs and independent approval for retries. Never reuse either A4 batch.
