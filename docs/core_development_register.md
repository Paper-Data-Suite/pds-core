# Core development and independent review register

## Core 0.6.8 stable qualification

The [owner's corrected Surface transcript](https://github.com/Paper-Data-Suite/pds-core/issues/258#issuecomment-8039139349) records 18/18 native ARM64 stages after bundle verification, without patching. The Surface machine reports remain on that device and were not independently inspected. The Claw AMD64 machine report records 18/18. Both exercised the same wheel. The [owner approved integration and stable GitHub publication](https://github.com/Paper-Data-Suite/pds-core/issues/258#issuecomment-8039222139) conditional on final identity checks. This supersedes earlier pending statuses. Historical receipts remain unchanged.

See the [stable release](https://github.com/Paper-Data-Suite/pds-core/releases/tag/v0.6.8) for the tagged source identity and checksums, and [migration and rollback guidance](releases/v0.6.8.md). Suite stays pinned. No shared activation or operational rollout is authorized.

## 0.6.8 corrected rehearsal · 2026-12-24

**Hold for a new native ARM64 run and owner review.** The [review record, receipts and Surface command](https://github.com/Paper-Data-Suite/pds-core/blob/1894f4cace14afe1b49cfc391b5b3e3d49a9ec0c/docs/issue258_corrected_rehearsal.md) supersede the earlier qualification for this candidate. All prior results remain attached to their original bytes. No merge, tag, publication, hosted CI, deployment or downstream change.

Frozen inputs are #261 `7ea142dac39a68dd1a27df42eae2520627981159`, #257 `3b52cc73fdf031c1391d53256e92bea2f86a2327` and #258 `1ddacea2f6d0a632683c03abadbc1cb99108d35a` over `87a30fcc0bc3498778a9e4de8fb1535e168d096b`. A fresh full GitHub clone using #258 tooling at `1894f4cace14afe1b49cfc391b5b3e3d49a9ec0c` recreated tree `f1e8ffadfc4c8b8eda5f275e8f642dbf567c6e29` and reproduced all three SHA-256 values with staged pinned dependencies.

- Wheel `b4fb914d4feb224a7f3c0a8e9f9f99a5049cd89354a4c0560a7a29a48f78549e`
- Normalized sdist `f1eec2470eddb79b2ac659d43c667ad11fd881a5805bd4955bc8880852585895`
- Core068-Surface.pyz `0874753212e4e4c7714c18dc6eb2d69b77ab49c4c08c5d148e213d04413ed12e`

The old integration failed 12 of 16 regression cases. The corrected focused suite passed 20. Both public writers now refuse ledger destinations before filesystem changes. Baseline publication and readback hold year then roster locks, including actual menu paths. Both close orderings and cleanup passed. #257 retains the approved scope.

Claw passed 4,139 source tests. All 24 Windows skips passed by matching identity in Debian. Native junction, recovery, static checks, strict archive checks, clean installs and all 115 runtime file comparisons passed. AMD64 run Core068-results-uz8dcghn passed 18/18 stages, 160 installed tests without skips and seven released consumer comparisons against seven stable controls, including expected Suite pin refusal. Its raw sdist digest remains in the receipt. The normalized sdist passed separately. Core068-results-kjtrr766 records the final ARM64 bundle refusing AMD64. Native Surface acceptance is pending.

## 0.6.8 local integration rehearsal · 2026-12-23

Local branch `local-core-068-rehearsal` built clean archive `bfb0bd1309ff4eb07c42acbf075ce33e4b3e43a1`, tree `a20729a5de7c23e2fed65d374519ba0ac62d3683`. The archive combines #261 e1ea418, #257 4597d4e and #258 3ca56fc with candidate version declarations, release verification, earlier refusal of unverified administration, explicit alias resolution and bounded manifest errors. Follow-up tooling 9c05834 adds installed probes only. No main merge, release tag, hosted CI or deployment. Stable remains 0.6.7. The following evidence belongs to these exact local bytes.

| File under dist/rehearsal-bfb0bd1 | SHA-256 |
|---|---|
| pds_core-0.6.8-py3-none-any.whl | `0fdf31acfac9e7942d4f87e0dc39bb0a7573e568169b7fff9bea0ff8731e86c3` |
| pds_core-0.6.8.tar.gz | `f1fd5cd93cadac04976636e973621cf10b2d3c45cfe5f394eaa5f42dabe12eee` |
| Core068-Surface.pyz | `e49a5639a0747ae6ba3db1d30c8d9645c02a051f1f7e316d5fe56679acf87214` |

- Native Windows AMD64 CPython 3.14.1. Source pytest 4,111 passed, 24 skipped. Supplemental Debian 3.13 filesystem selection 31 passed and one Windows-only skip. Real Windows junction creation, redirect refusal, fresh retention and simulated expiry with target preservation passed. These checks do not claim Windows symlink privileges. Ruff, strict mypy, whitespace, clean archive build with --no-isolation using the development backend, strict Twine, contents and both fresh installations passed.
- Installed #261, #256 and #257 probes 138 passed plus three additional boundary checks. Reopened tracked and untracked writes, explicit activation, raw drift, interruption, separate restore, authorization boundary and registration race. Legacy catalog rebuilds read both ways. Genuine 0.6.7 refused schema 2, both canonical listings and mixed rebuild with previous catalog preserved. No private producer or consumer permission is inferred.
- Verified GitHub assets and both offline matrices, 7/7 per Core version. ScoreForm 0.13.0, Quillan 0.10.6, Concord 0.3.4, Meridian 0.4.3, Portia 0.2.0, Vitrine 0.4.0 and Suite 0.2.0. Installed identity, pip check, providers and help/version verified. Released Quillan and ScoreForm wrote untracked rosters and refused tracked overwrites. Suite recognized ScoreForm under 0.6.7 and rejected 0.6.8 as pinned. No managed override. V5 offline controls 45 passed.
- Pending native ARM64. Transfer only the verified pyz to a local non-synced directory on Surface. Use native standard CPython 3.14 with `py -3.14 -I .\Core068-Surface.pyz` after checking SHA-256. Return report.json and summary.txt from the printed temporary result directory, plus the failed step log if needed. The launcher refuses emulation, verifies bundled inputs, uses disposable environments and retains diagnostics.
- Review and approval precede feature merges and stable publication. Reconcile final source, version checks and packaging workflows before tagging. Requalify changed bytes. No future module release or Suite composition required for Core. Live evidence remains off, shared administration requires separately verified deployment. Earlier work orders and prerelease statements below are historical.

## Core work order · 2026-12-23

**Goal.** Finish Core as a standalone package with safe defaults and compatibility against currently released consumers. Downstream app features and their activation remain independently tracked. The [#261](https://github.com/Paper-Data-Suite/pds-core/issues/261), [#257](https://github.com/Paper-Data-Suite/pds-core/issues/257) and [#258](https://github.com/Paper-Data-Suite/pds-core/issues/258) issue checklists govern completion. Earlier sequencing, Lab admission requests and draft release gates are historical.

1. **Finish [#261](https://github.com/Paper-Data-Suite/pds-core/blob/14d506447e8ce9a6a3e9cddd4b8bebae180dbe54/docs/issue261_b1.md) now.** Check the remaining Core entry points, legacy calls, baseline activation, refusal and recovery. Prove the proposed supported scope against unmodified callers. Preserve exact review and ordinary untracked behavior. Classify unresolved external routes with their existing owners.
2. **Implement [#257](https://github.com/Paper-Data-Suite/pds-core/blob/1c3ef70f6bc65b657be741009b361bc7173ca90c/docs/issue257_academic_evidence_adr.md) under the approved v1 contract.** The 2026-12-23 decision covers the [fixture outcomes](https://github.com/Paper-Data-Suite/pds-core/blob/1c3ef70f6bc65b657be741009b361bc7173ca90c/docs/issue257_joint_fixture.md) for Core, Concord and Meridian. Reconcile the branch with current main and test the Core boundary with fictional inputs. Verify registration changes at commit, legacy-only catalog rebuilds and default-off behavior. No parallel adapter work or further design sign-off for unchanged semantics. Shared activation remains blocked.
3. **Prepare [#258](https://github.com/Paper-Data-Suite/pds-core/blob/3ca56fc57586e7f45049ff9983b53f2a16f9bfdb/docs/issue258_compatibility.md) from reviewed integrated main.** Carry the compatibility audit tooling forward. Confirm version, reconcile prerelease declarations, qualify the same wheel on native AMD64 and ARM64 against the seven stable releases, and verify package artifacts. Reuse the results for the installed checks under both features. Request stable publication approval with the exact candidate and limitations.
4. **After Core ships**, each application adopts and tests its own paths against the published artifact. Suite #75 qualifies the managed combination before activation. Do not silently enable shared history administration or new publication in a mixed workspace.

A feature closes on reviewed Core merge with its evidence and explicit limits. Release failures stay blocking under #258 and reopen affected feature work when necessary. A published artifact alone cannot close another repository's issue.

## Integration prerelease · 2026-12-23

[0.6.8.dev1 and installation instructions](https://github.com/Paper-Data-Suite/pds-core/releases/tag/v0.6.8.dev1) · [wheel](https://github.com/Paper-Data-Suite/pds-core/releases/download/v0.6.8.dev1/pds_core-0.6.8.dev1-py3-none-any.whl) · [SHA256SUMS](https://github.com/Paper-Data-Suite/pds-core/releases/download/v0.6.8.dev1/SHA256SUMS)

- Source `68c8e9630f7d58559fa300b3eab706199c81f323` on #261 adds only version metadata and corresponding test expectations to c08aa3d430f00a965b02833aac3548da9fd23e96. Published tag verified. Downloaded wheel SHA-256 `5e04ddac533467fdf29d65b94884750b42592ebef9eb39b1e1c49d823c5c957d`. Both assets matched the local build.
- Windows AMD64 Python 3.14.1. Clean git archive wheel build, strict Twine, Ruff, mypy (412 files) and whitespace checks passed. Source pytest 4,028 passed, 23 symlink skips and one junction timestamp skip. Isolated offline install passed pip check, metadata, both entry point loads, CLI help, tracked and untracked saves, membership and raw drift refusal.
- [#256 membership](enrollment_history_contract.md) and [#261 review v1](issue261_b1.md) are available for synthetic development. No new #257 publication vocabulary. Preserve exclusive administration, refuse stale or unsupported writes and retain uncertain state. No downstream activation or operational pin changes. Stable remains 0.6.7. Final version depends on accepted scope.
- Explicit prerelease selection satisfies all seven inspected pyproject ranges. Each module owns older-version, installed API and regression checks. Results remain open. Final integrated #258 qualification on AMD64 and ARM64 precedes separate Suite composition acceptance.
- **No Lab changes required** at [6138683](https://github.com/Paper-Data-Suite/pds-synthetic-lab/tree/613868374ab0ef85cb953ca837255526a31b8835). All 37 imported Core symbols in generator scripts resolved against the installed wheel. No blocking dependency declaration or change to generated roster, routing, standards, calendar or publication formats found. Existing fixtures need no migration. This was a source and dependency check only.

### Downstream development checks

- [scoreform #232](https://github.com/Paper-Data-Suite/pds-scoreform/issues/232)
- [quillan #432](https://github.com/Paper-Data-Suite/pds-quillan/issues/432) · [quillan #426](https://github.com/Paper-Data-Suite/pds-quillan/issues/426)
- [concord #189](https://github.com/Paper-Data-Suite/pds-concord/issues/189) · [concord #159](https://github.com/Paper-Data-Suite/pds-concord/issues/159) · [concord #160](https://github.com/Paper-Data-Suite/pds-concord/issues/160)
- [meridian #152](https://github.com/Paper-Data-Suite/pds-meridian/issues/152) · [meridian #131](https://github.com/Paper-Data-Suite/pds-meridian/issues/131)
- [paper-data-suite #74](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/74) · [paper-data-suite #75](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/75)
- [vitrine #120](https://github.com/Paper-Data-Suite/pds-vitrine/issues/120) · [vitrine #119](https://github.com/Paper-Data-Suite/pds-vitrine/issues/119)
- [portia #68](https://github.com/Paper-Data-Suite/pds-portia/issues/68) · [portia #69](https://github.com/Paper-Data-Suite/pds-portia/issues/69)

## Source review history

Updated 2026-12-23. Fetched origin and fast-forwarded #261 and #258. #257 was current. Main remains 87a30fcc0bc3498778a9e4de8fb1535e168d096b. Development results only. No integration, release qualification or activation.

Core owns its tests, reruns, results and release checks. Synthetic Laboratory provides tools to generate fictional data. Request fixture changes only when a new data contract requires them. No Lab approval, one-use batch or device pair is required for routine tests. Use isolated temporary workspaces, profiles and caches outside synced storage. Never access a real school workspace, production data or backups. The old Lab requests are withdrawn. Their manifests remain as historical lists of test cases.

| Issue and branch | Exact candidate and review material | Next gate |
|---|---|---|
| #261 · 261-enrollment-history-writer-adoption | [B1-R2 contract](issue261_b1.md) and [manifest](issue261_b1r2_request.json) at 956b6cd8c97daaef1284ce46e1bca0c394d2bfd6. Classified observation 878d18a416e4950df352c5cf201b5ab42d51ffb0, order and edit review 74dd887733c7a125cc0477e6d705cd8da02d5449, writer candidate 23f2683ad73e08de66f49fbcc027e0087546611b. | [Source re-review complete](https://github.com/Paper-Data-Suite/pds-core/issues/261#issuecomment-7978690284). 71/71 passed at 23f2683 and after adoption. The prior witness reproduced a stale commit, now refused. See the current contract above for CLI and menu scope. Downstream adoption remains open. |
| #257 · 257-academic-evidence-publication-interoperability | [Reconciled ADR and joint fixture](https://github.com/Paper-Data-Suite/pds-core/blob/8bca7cf30042eaed512acf673074444108975001/docs/issue257_joint_fixture.md) at 8bca7cf30042eaed512acf673074444108975001. Three old-reader controls cover canonical discovery, invalid-record audit, failed rebuild preservation and digest mismatch. | [35169cc](https://github.com/Paper-Data-Suite/pds-core/commit/35169cc835f17118dd65a96e03460bba95d8a69b) passed 3/3 reader and four result lifecycle controls. Full suite 3,940 passed, 24 skipped. These results predate the v1 decision above. Implementation and installed testing remain open. |
| #258 · 258-compatibility-audit | [Audit](https://github.com/Paper-Data-Suite/pds-core/blob/056456276698cdd1eeb77209f439b2c964f41bbf/docs/issue258_compatibility.md) and [manifest](https://github.com/Paper-Data-Suite/pds-core/blob/056456276698cdd1eeb77209f439b2c964f41bbf/docs/issue258_source_request.json) at 056456276698cdd1eeb77209f439b2c964f41bbf. Offline v5 qualification candidate 5296e27ebdc93491f169d2fd39763a9d0e8e0e79. | [94dd1a8](https://github.com/Paper-Data-Suite/pds-core/commit/94dd1a89dd161a685bfccc32005f2d08aa94f39e) passed 45/45 offline. Fixed two stale #229 expectations and rejected direct dependency references in v5 preflight. Full suite 3,983 passed, 24 skipped. The proposed profile requires B1-R2. No installed execution, release branch or artifact until integrated scope and version are approved. |

## Evidence boundary

- [Writer matrix](issue261_writer_adoption.md), [A4 failures](issue261_a4_claw.md) and [A4 receipts](issue261_writer_decisions.md) remain unchanged. Only f565f3e58b78a5917e1f5c6f58a648d2e7452c16 passed the 12 Claw source cases in batch core261-a4-batch-178f49543cb2e619, receipt f5edd375e5f5e569d1d2e199e978f90668511215ac7dafa28cef1f5f5ccdaed1. Both A4 batches consumed. Preserve #260 [native registrations](synthetic_lab_adoption.md).
- Windows AMD64 Python 3.14.1, isolated synthetic workspaces, profiles and caches. Ruff, strict mypy and whitespace checks passed on all three branches. Each suite skipped 23 symlink cases and one Windows junction timestamp case. No skips in the requested case lists. No duplicate Surface development run. These source runs did not build or install an artifact or use hosted CI. The separate dev1 build is recorded above.
- Original B1 characterization e4de114ec64c877d497a0295ab511488a802de73 and candidate 2fd1e15ec27416801ff96bf82972d03b84c55552 remain historical. The [review](https://github.com/Paper-Data-Suite/pds-core/issues/261#issuecomment-7972915536) prompted literal full CSV oracles, ordered previews and changed-edit refusals. Separate classified observation must distinguish uncertainty even when files are unchanged. Additional stage checks stop on raw drift around preparation and before finalization, with pending evidence retained. No results transferred across identities.
- #261 full suite 4,028 passed, 24 skipped. At 878d18a the prior classified case failed with stale_commit, roster and inventory changed, one new entry. After binding raw bytes in #256, refusal left the full inventory unchanged. Existing-class classroom imports, edits and the interactive roster review CLI now use B1. Original two-command CLI stays history-absent only. Separate first enrollment remains outside B1. Refuse mixed additions and removals, paired writes and unverifiable custody on the reviewed path. Synthetic interruption and separate restore passed. Real provider behavior and mixed installed versions remain unqualified.
