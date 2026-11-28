# Core #244 — v0.6.7 candidate qualification

**Status:** Local candidate gates passed on Windows. PR #254 tracks exact-head
Windows and Ubuntu CI. Owner review, merge, post-merge qualification, and
publication are separate gates. This document does not identify a published
release.

## Source and scope

The candidate advances package and runtime versions to 0.6.7, preserving the
0.6.6 release and all v1–v3 consumer fixtures as historical evidence. It adds
v0.6.7 artifact, installed acceptance and checksum tooling, a v4 authenticated
released-consumer fixture, and CI gates. No new Core feature source was
reimplemented. The November 28 owner correction waives the physical Notes
sync trial; it does not waive local safety or genuine Suite backup/restore.

## Executed local evidence (2026-11-28)

| Gate | Result |
| --- | --- |
| Deterministic Notes service, storage, menu and CLI focus | 84 passed, 2 Windows symlink skips |
| Full source pytest | 3,890 passed, 23 Windows environment skips |
| Repository Ruff and strict mypy | Passed; 393 typed source files |
| Candidate wheel and sdist build, exact artifact inspection, Twine | Passed |
| Isolated wheel and sdist installation, `pip check`, v0.6.7 installed acceptance | Passed in both environments |
| Exact committed-source archive wheel/sdist classroom qualification at `7363b5f97d35a9c3132c1565bb50ad1cf46604f8` | Passed in both environments |
| Isolated wheel Notes menu and CLI lifecycle, exit codes 2/3/4/5, conflict preservation | Passed |
| Six authenticated released consumer wheels, isolated installation, public contracts and CLI | All six passed |

The consumer fixture pins ScoreForm 0.13.0, Quillan 0.10.6, Concord 0.3.4,
Meridian 0.4.3, Vitrine 0.4.0 and Suite 0.1.0. Downloaded wheel bytes matched
their GitHub release asset SHA-256 digests. Actual wheel metadata admits
Core 0.6.7 within each declared `<0.7` range. Vitrine 0.4.0 declares a
routing provider, reflected only in the new v4 fixture. These checks establish
ordinary dependency and Core API compatibility. Suite 0.1.0's exact managed
composition is a separate admission boundary.

## Genuine Suite Notes backup/restore

The isolated released composition used Suite 0.1.0 wheel SHA-256
`4830a3cbffad7c2a6ad237df8730e8da1acb78c7f462bfef683d8d889ee162b9`
and its exact admitted Core 0.6.3 wheel SHA-256
`98d7596ce0eed26e4d56a17bbbbd644db3014259b56a45783a173fe8237af5e5`.
The installed distribution versions and `pip check` passed outside the source
checkout. Candidate Core 0.6.7 created a synthetic task and a divergent,
noncanonical conflict copy in a disposable source workspace. Suite's real
`backup create`, `backup verify`, and `backup restore` commands succeeded.

The source, backup payload, manifest, and restored relative file maps matched
in size and SHA-256 for the original Note, divergent conflict copy, and
unrelated sentinel. Source bytes were unchanged. Candidate Core refused
list, show and edit against the restored unresolved conflict. The two Notes
hashes were distinct:

| Relative file | SHA-256 |
| --- | --- |
| Canonical synthetic Note | `ecd4a5ca087e73cca43a5f681799805e6ad3757d3dd9cef51e2fd5de0930d216` |
| Injected synthetic conflict copy | `a039d19e427b67d34c1d52f032a5d9a5f86f764ca0b3e46d816ac5792c` |

The repeatable gate is `scripts/qualify_issue244_notes_backup.py`, taking an
isolated Suite Python, absent work root and evidence path. The check proves
opaque file custody, not Suite Notes UI, backup publisher authentication,
encryption, cross-device transport, distributed locking or provider conflict
resolution. The owner waived the Notes-specific physical sync trial; no such
trial was performed.

## Remaining release gates

The PR CI matrix must pass at its final head, including Ubuntu's four mandatory
symlink boundary cases without skips. Inspect final PR evidence before owner
approval. After approved merge, repeat
the established exact merged-source build and asset checks, then publish the
official tag and release only with separate owner approval as requested in
issue #244. Downstream Suite and producer adoption remain separate work.
