# Core #244-B — Notes safety and Suite backup acceptance

## Owner scope decision (2026-11-28)

The dedicated physical cross-device Notes synchronization trial is waived.
The owner has established that ordinary files in the selected OneDrive workspace
synchronize between the MSI Claw and Surface. Notes stores ordinary JSON files
in that workspace. This is context for the storage choice, not evidence that a
Notes-specific transport experiment was performed. Core does not guarantee
instant synchronization, distributed locking, or provider conflict resolution.

## Safety and source identity

Use a unique disposable synthetic workspace outside the owner's active
classroom workspace. Do not change saved workspace preferences. Pass
`--workspace` explicitly to Core and set `PDS_WORKSPACE_ROOT` only in the
isolated Suite process. Record the exact candidate commit, commands, results,
file paths, sizes, and SHA-256 hashes. Keep conflict evidence under
`.pds/notes/v1/`; keep test scripts and reports outside that collection.

## B1 — Deterministic Notes qualification

Exercise public service, CLI and callable menu operations: create, list,
search, edit, archive, unarchive, Task complete and reopen. Confirm two
independent consumers can access the same explicitly selected workspace.
Verify stale revision refusal, same-revision changed-byte refusal, atomic
same-directory staging and replacement, failed-write preservation, malformed
or unsupported record refusal, and safe workspace switching. Introduce a
noncanonical synthetic conflict copy and confirm list/show/edit refuse while
both original and copy retain their exact bytes. Record which checks ran on
Windows and which required Ubuntu symbolic-link support. A local simulation
does not attest to OneDrive transport.

## B2 — Genuine Suite backup and restore

Use official Suite v0.1.0 wheel (SHA-256
`4830a3cbffad7c2a6ad237df8730e8da1acb78c7f462bfef683d8d889ee162b9`)
with its bundled exact Core v0.6.3 admission (wheel SHA-256
`98d7596ce0eed26e4d56a17bbbbd644db3014259b56a45783a173fe8237af5e5`)
in a separate fresh environment. Authenticate release assets and installed
metadata, run `pip check`, and verify the selected source before backup. Do
not alter Suite's manifest or bypass admission. This composition qualifies
opaque custody of Notes bytes, not Suite Notes UI or candidate Core admission.

With process-local `PDS_WORKSPACE_ROOT` set to the synthetic source, run:

```text
pds backup create --destination EXTERNAL_PARENT --yes
pds backup verify BACKUP_ROOT
pds backup restore BACKUP_ROOT --destination NEW_EXTERNAL_ROOT --yes
```

Use disposable external parents outside the source and live workspace and a
previously nonexistent restore target. Compare source, backup payload,
manifest and restored `.pds/notes/v1/` relative paths, sizes and SHA-256
hashes, including the injected conflict copy and an unrelated sentinel.
Verify no source mutation. With candidate Core and explicit `--workspace`,
confirm the restored collection still refuses unresolved conflict evidence.
On a separate disposable copy, resolve the conflict and verify the original
record remains readable. Restore does not select the restored workspace.

If released Suite admission or filesystem checks refuse the fixture, record
the exact refusal as a release blocker. Do not weaken the safeguards. No
backup encryption, publisher authentication, or multi-user isolation claim
follows from this qualification.

Reference: [Suite backup](https://github.com/Paper-Data-Suite/pds-paper-data-suite/blob/v0.1.0/docs/operations/workspace-backup.md),
[restore](https://github.com/Paper-Data-Suite/pds-paper-data-suite/blob/v0.1.0/docs/operations/workspace-restore.md).

The B1 and B2 execution evidence belongs in the #244 qualification report;
this protocol alone is not evidence that either gate passed.
