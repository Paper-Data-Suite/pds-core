# #261 B1 · exact review for an existing active class

[Regression case list](issue261_b1r2_request.json) · [Original request retained](issue261_b1_request.json) · [Pair decisions](issue261_writer_decisions.md) · [Register](core_development_register.md)

## Core adoption on 2026-12-23

The classified witness at 878d18a failed with `CLASSIFICATION=stale_commit roster_changed=True inventory_changed=True new_entries=1`. The reviewed CSV had changed from CRLF to LF without changing the canonical token. All 71 B1-R2 cases passed separately at 23f2683. On this branch the same witness now reports `CLASSIFICATION=refused roster_changed=False inventory_changed=False new_entries=0`. All 71 passed again. Original witnesses, manifests and A4 evidence are unchanged.

The #256 review now also binds the raw roster digest in memory. Existing canonical membership tokens, persisted records, public call patterns and legacy low-level writer defaults remain compatible. A stale review must be discarded. No previous preview can authorize the new command.

For an existing active class on verified local non-synced storage, use the classroom import or individual edit menu, or run one interactive command with absolute paths. For example, with fictional inputs on Windows

```powershell
pds-core --workspace C:\Synthetic\School roster review synthetic --year 2026-2027 --candidate-csv C:\Synthetic\candidate.csv
pds-core --workspace C:\Synthetic\School roster review synthetic --year 2026-2027 --change-file C:\Synthetic\edit.json --format json
```

Review both ordered rosters and the history indicator. Type CONFIRM only to apply that exact proposal. Other input or EOF cancels. The change file uses the existing student-preview JSON schema. The CLI prints teacher-visible records to stderr even in JSON mode. Keep that stream private. Stdout reports the outcome. Input errors exit 2, review refusals 4 and uncertain publication 7. Inspect the precise error code before proceeding.

Both adapters use the same existing-class commit. File identity and digest are checked around parsing, after confirmation and under the locks before publication. No fallback on refusal. The classroom's distinct first-enrollment path still requires an absent roster, active metadata and locked history absence. The older two-command CLI remains roster-only and refuses existing history. Neither legacy route provides the exact existing-class guarantee. Paired writes and automatic ID substitution remain unsupported.

The synthetic interruption test terminates a writer after roster replacement before finalization. Reopening reports conflicted history and the observed current absence. A separate restore of the pre-change copy returns the original membership and history head while the interrupted workspace retains its pending evidence. This is source coverage only.

## B1-R2 source follow-up

In response to [review 7972915536](https://github.com/Paper-Data-Suite/pds-core/issues/261#issuecomment-7972915536), all twelve tracked and untracked publication cases now use literal CRLF CSV expectations independent of Core serialization. Compare current rows, proposed rows, ordered headers, saved bytes and reopened values. Require a stale refusal even if a changed edit happens to produce the same rows. The 71 candidate IDs include all 53 original IDs. Preserve the original B1 and A4 identities.

The original wrapper could count an uncertain exception as refusal. Capture stdout and exceptions from the new classified node at 878d18a416e4950df352c5cf201b5ab42d51ffb0. Only refused with an unchanged snapshot passes. Preserve stale_commit, uncertain with typed outcome, unexpected returns, inventory drift and harness errors as distinct failures. Never classify an unobserved outcome by snapshot alone.

Source audit found a window after preparation where canonical comparison could conceal a raw change. B1-R2 rechecks class files between locks and checks exact year, metadata and CSV bytes around tracked preparation and before finalization. A drift after preparation retains pending evidence without calling the roster writer. A mismatch after replacement leaves history unresolved and must block ordinary saves and unverified cleanup. Untracked readback rechecks absence through the final observation. These are local checkpoints, with no atomicity against nonparticipating writers. The original B1-R2 candidate left #256 unchanged. The follow-up above adds raw checks there. Reserved device names and a leading BOM in the first header are refused to prevent ambiguous targets or silent header loss.

For downstream activation require a qualified artifact plus `pds_core.reviewed_roster.REVIEWED_ROSTER_VERSION == 1` and the following interfaces before enabling an adapter. No current release or managed composition meets this gate.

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

Both metadata and roster must already exist. Refuse first enrollment, creation and paired overwrite here in either order, including one missing object, remnants or existing history. Separate setup remains subject to the [writer decisions](issue261_writer_decisions.md). No raw locks, fallback, automatic retry or repair. See the Core adoption section for the supported CLI and classroom routes.

| Signal | Action |
|---|---|
| RosterReceipt.outcome committed, no_change, cancelled | Refresh on success. No change and cancellation add no record. A cancelled receipt carries only the reviewed head. |
| RosterReviewError.reason scope, stale, busy | Stop, refresh selection and review again. Never break locks. |
| custody, unavailable, unsupported, identity | Verify local custody, class completeness, input and identity. Inaccessible or malformed evidence cannot authorize an absent-history save. |
| pending, conflict | Inspect canonical state and history together. Preserve both. |
| EnrollmentCommitError.outcome history_uncertain, roster_uncertain, roster_committed_history_uncertain | Apply the [recovery contract](enrollment_history_contract.md). Reopen in a fresh process, retain evidence, inspect current presence separately. Only explicitly confirmed eligible cleanup may remove an already finalized preparation. Never replay an uncertain save. |
## Core regression tests

Core owns its tests, reruns, results and release checks. Synthetic Laboratory provides tools to generate fictional data. Request fixture changes only when a new data contract requires them. No Lab approval, one-use batch or device pair is required for routine tests. Use isolated temporary workspaces, profiles and caches outside synced storage. Never access a real school workspace, production data or backups.

Run `python -m pytest tests/test_issue261_reviewed.py` in the isolated Core test environment. Check the complete saved and reopened roster, membership, history and unrelated files. Keep failures visible and rerun after fixes.

Run `python -m pytest -s tests/witness_issue261_classified.py` separately on the prior revision identified above to characterize legacy behavior. A stale publication is a failure of that legacy path. Report it separately from the reviewed writer results. Preserve earlier A4 evidence.
