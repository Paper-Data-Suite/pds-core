# #258 · release review and migration draft

2026-12-22. Preparation only on 258-compatibility-audit. No final release branch, version change, RC, package publication or managed approval. The version 0.6.8 is provisional.

## Core development results on 2026-12-23

Windows AMD64, Python 3.14.1, isolated synthetic profiles. All 45 manifest cases passed on 2d342fa and again after correction. The first full run found two stale #229 expectations about the candidate set. Preserve v1 through v4, reject relabeling a six-row fixture as v5, and keep 0.6.9 outside the reviewed set. The corrected suite passed 3,983 cases with 24 platform skips. Ruff and strict mypy passed.

The v5 CLI now checks the candidate and all wheelhouse metadata before environment creation. Pip's no-index mode permits direct references. Reject those references even in transitive or optional dependencies. Use a wheel-only directory. The synthetic checks do not establish completeness, artifact authenticity, external network isolation or successful installations.

No RC was built or run. Recheck the exact #261 adapter surface, tracked and untracked actions, original roster-only refusals, changed source bytes and uncertain outcomes on the eventual integrated candidate. Keep #257 blocked pending the joint contract and reader deployment decision.

## Baseline and scope

The [released baseline](releases/v0.6.7.md) tag resolves to 0431ecb992898772f150dbda761c411f00a7ec21, tree f97b9d07f543953509e423431084060454013bc5. GitHub release API metadata matched all four recorded digests, including wheel f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd and sdist a9d633c0620b7cc1a03b0011cea85b1ee8f727338194e455afaa77e6423241ff. Rehash actual bytes at admission. Reject substitution of the #260 development wheel 85da3eaf06b185b8a4ccb5063c31463df043da39925d92a2d786e067f5d66deb despite matching version.

- #256 via PR #259 at f81b5ed0ae3c7feb6ea84cfec64320a8eef3f626, tree 98dde4ff65adbb6f8e89d6b14a92dce89b1c7e5d. Adds opt-in history, membership queries, reviewed recovery and classroom flows.
- #260 via PR #262 at 87a30fcc0bc3498778a9e4de8fb1535e168d096b, tree 187e75577a69fac1b6b1ef44d030d66f171bc4a9. [Native reference evidence](synthetic_lab_adoption.md) remains scoped to those artifacts.
- From v0.6.7 to this main, Python >=3.11, no runtime dependencies, pds-core and core entry points remain unchanged. Academic catalog application ID validation received a typing correction. No new canonical publication kind.
- #261 requires [writer review](https://github.com/Paper-Data-Suite/pds-core/blob/a78134c1c68f3219514b4cf962a0416d010ca0be/docs/issue261_b1.md), adapter dispositions, adverse and mixed-version qualification. #257 requires [joint decisions](https://github.com/Paper-Data-Suite/pds-core/blob/39c092616479a03a8f2403b697c61172e670d359/docs/issue257_joint_fixture.md). No release-driven deferral. Reassess version and bounds before any release branch.

## Released consumers

[Fixture v5](../tests/fixtures/released_consumers/v5/manifest.json) at b98fe1e3e77b3968699a1155b91b30a9aafc95c9 pins GitHub wheel names, URLs and SHA-256. Tagged pyproject declarations and release digests checked against the [source matrix](https://github.com/Paper-Data-Suite/pds-core/blob/4b56398a78b313f18cd4623b0256018149e60233/docs/issue261_writer_adoption.md). These are source and metadata observations. No new installed results.

| Release | Declared Core | Command | Additional native gate |
|---|---|---|---|
| ScoreForm 0.13.0 | >=0.6.5,<0.7 | scoreform | #232 roster, session return and result publication |
| Quillan 0.10.6 | >=0.6.5,<0.7 | quillan | #432 before #426, staged saves and result publication. Development 7b0e712 requires >=0.6.7 |
| Concord 0.3.4 | >=0.6.6,<0.7 | concord | Scored reader regression, #189 separate non-scored contract |
| Meridian 0.4.3 | >=0.6.5,<0.7 | meridian | #152 membership and #131 authorization, no grading inference |
| Portia 0.2.0 | >=0.6.3,<0.7 | portia | Module operations, intervention regression. No declared publication or routing entry point |
| Vitrine 0.4.0 | >=0.6.6,<0.7 | vitrine | Routing, module operations, Suite pin mismatch review |
| Suite 0.2.0 | >=0.6.3,<0.7 | pds | #74 KEEP, guarded apply and restore, #75 exact composition |

Clavis tree 72405452acb0f0c4d1b0d2018878be33a0d852ab and Studio d07b609ef95514deb5843fb9de7d4e438f8e4457 returned complete recursive listings without TOML, requirements text, setup.py, setup.cfg or package.json declarations. No floor inferred. Any move to 0.7 requires revisiting all seven upper bounds. Even within range, require exact capability and artifact approval.

## Second source audit and qualification boundary

Core runs the [45 offline tests](issue258_source_request.json) locally. The former Lab request is withdrawn. Use isolated temporary directories, an empty synthetic workspace and separate profiles and caches outside synced storage. Never access real school data or backups. Keep network access and actual child commands disabled. Use synthetic ZIPs and package directories with mocked installations. Fix failures and repeat locally. These tests do not establish installed compatibility.

| Stage | Previous risk | New v5 gate |
|---|---|---|
| Fixture | A valid-looking replacement digest could change a row | SHA-256 of LF-normalized v5 bytes must be 4cc20892b48edc6bc74b17214c6c8d568169063631716812d675de1758f38877. Pin all seven consumers and tagged CLI targets. |
| Wheel inspection | Matching version with old package surface, ambiguous metadata or duplicate targets | Require approved candidate digest, enrollment and existing public modules, four standards libraries and exact console scripts. Reject duplicate or case-aliased members and mismatched metadata owners. |
| Acquisition | Per-row download and unconstrained index resolution | Preflight all staged wheels and digests before the first environment. Use offline binary dependencies and recheck both selected artifacts before installation and after probes. |
| Installed identity | Outside-checkout check could accept another copy of the same version | Check actual package inventory and bytes, METADATA and entry points against each wheel, isolated interpreter prefix and package origins. Check #256 and the provisional #261 order-aware review and explicit confirmation surface. |
| Consumer commands | A zero exit or arbitrary JSON could pass | Require exact component, versions, digests, import and provider results. Check nonempty help and the exact command name and version, case-insensitive. |
| Receipt | Empty, duplicate, incomplete or inconsistent success rows could pass | Require one complete row per reviewed consumer in order. Stop on the first invalid row. Preserve failed results. Create the evidence file exclusively. |

This v5 profile targets the proposed composition containing B1-R2. Approval of a different writer contract or release version requires a reviewed fixture and probe update. The check does not certify adapter behavior or the pending #257 decision. V1–v4 still use historical fixture sets. The workflow currently names v4 and 0.6.7, and the release and installed verifiers target 0.6.7. Do not use those results as v5 acceptance.

The real runner is **separate from offline tests**. Core release tooling must authenticate an explicit v5 fixture, Core wheel, approved SHA-256, complete platform-specific binary wheelhouse including transitive dependencies, empty work root and new receipt path. Supply these via `--fixture`, `--core-wheel`, `--core-sha256`, `--wheelhouse`, `--work-root` and `--evidence`. Verify all paths and ancestry before invocation. The CLI default still selects a historical fixture. Disable network externally, prohibit remote dependency references and provide isolated environment variables before launching any Python or pip process. The runner cannot authenticate its own admission or enforce machine isolation. Record platform, interpreter, controller, source, dependency and inventory hashes and raw output in Core release evidence. A preflight exception requires a retained external failure receipt even if no result JSON exists.

## Draft teacher release notes and migration

Verified enrollment history records membership observed from an explicitly confirmed baseline onward. Existing rosters remain current. No automatic conversion or backfill occurs. Before enabling history, coordinate all writers and verify a restorable backup of class metadata, roster, ledger and related work. Use the classroom history action only in an approved composition. Keep older writers away from tracked classes.

A prior observation cannot establish attendance dates, transfer, authorship or grading eligibility. On stale review, reopen and review the class again. On an uncertain save stop and preserve pending files, finalized records and locks. Follow [reviewed recovery](enrollment_history_contract.md). Restore only to a separate verified location and compare class incarnation and complete lineage before any switch. Never downgrade in place after incompatible publications. Omit claims for #261 and #257 until accepted.

## Consolidated qualification procedure for Claw and Surface

1. After accepted feature merges, verify clean main commit and tree, release version and dependency floors. Freeze the reviewed release commit and raw tree. Bind synthetic fixture revision, guards, launcher, source archive, fixture hashes, protected inventories, Python executable, native architecture, build backend, tools and dependency hashes. Stop on drift. No reuse of a consumed context.
2. In separate isolated source and build contexts use the pinned interpreter for `-m ruff check .`, `-m mypy .`, `-m pytest tests` and `-m build --no-isolation` with pre-provisioned dependencies. Record collections, skips, complete failures and reproducible build environment including source epoch. No fetching dependencies. Inspect clean wheel and sdist contents, metadata, resources, entry points and accepted modules. Adapt the version-specific v0.6.7 verifier after scope freeze. Run Twine checks and record both SHA-256 hashes. Bind the same wheel to both native runs.
3. Use approved release inputs and fresh native win-amd64 and win-arm64 measurements. Reject emulation, stale markers, reparse or sync overlap, profile leakage and source shadowing. Verify exact installed inventories and pip check, run isolated imports and help/version for each fixture row, validate all declared and absent providers. Core verifies isolation before invoking installation scripts.
4. Exercise released control, new Core with old consumers, adopted adapters and combined Suite. Verify unsupported new-on-old refusal. Include Notes, teacher commands, routing, Standards, periods, registry, catalog and module operations. Use each platform's own fresh isolated copy of the #260 synthetic fixture and 12 membership observations before mutation. Include pending restart, paired refusal, stale writes, independent restore and cross-module readback. Require exact #257 reader disposition before any evidence-only publication.
5. Compare protected inventories throughout. Record native command, revision, runtime, run ID, artifact and receipt digests, permitted deltas and failures. Retain evidence with the Core release. Require release owner approval and Suite #75 disposition. No authenticated RC invocation is available before source freeze and artifact verification.
