# Core Synthetic Lab adoption — #260

Core accepted the installed enrollment-history candidate on both native Windows platforms. [Slice D](#dual-native-evidence) records the results and Lab registrations. Sections A through C describe the original plan.

## Authority and frozen inputs

- Core base `f81b5ed0ae3c7feb6ea84cfec64320a8eef3f626`, tree `98dde4ff65adbb6f8e89d6b14a92dce89b1c7e5d`, package version 0.6.7 (development source after #256, not the released wheel).
- [Core #260](https://github.com/Paper-Data-Suite/pds-core/issues/260), [Suite #72](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/72), [Suite #73](https://github.com/Paper-Data-Suite/pds-paper-data-suite/issues/73), [Lab #1](https://github.com/Paper-Data-Suite/pds-synthetic-lab/issues/1).
- Stable fixture family: `pds-synthetic-lab-v1`. [Safety contract](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/main/SAFETY.md) is authoritative; reverify current revision before execution.
- Examined shared candidate/runtime machinery at Lab `613868374ab0ef85cb953ca837255526a31b8835` / tree `451c254cc98e239814f523b92a835380ffabdf1c`: `scripts/suite23_runtime.py`, `scripts/lab_fixture.py`, `scripts/candidate_runtime.py`, `docs/suite23-handoff.md`. This is a reviewed historical input, not permission to execute an outdated controller.
- Released v0.6.7 reference wheel SHA-256 `f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd` (historical #256 D2 receipt; authenticate against release before use). A #256-containing wheel with the same version string is not this release.

## Mandatory execution boundary

Never read, enumerate, copy, hash, modify, or derive inputs from production student records or workspace, even read-only. The approved guarded local Lab is sufficient for bounded, reviewed first-party tests; it is not OS isolation. Independently restrict or block unbounded experiments. No normal installation, saved preference, sync state, security settings, or teacher launcher changes.

Use the Lab's actual verified non-sync root and explicit marker-bound per-run clone; do not assume a path exists. Guard before importing candidate or other PDS code. Verify canonical containment, marker identity, ownership, no redirect/reparse/alias escape, and sealed-source immutability. Pass explicit workspace root everywhere, set PDS_WORKSPACE_ROOT to the same clone, and isolate HOME, USERPROFILE, APPDATA, LOCALAPPDATA, XDG_CONFIG_HOME, TEMP/TMP. Clear inherited configuration/import authority, including PYTHONPATH and PYTHONHOME; invoke reviewed lab-only interpreter outside the source checkout for installed probes. Neither a venv nor Python -I is a sandbox. Never resolve or inspect a production default as a comparison. Require actual Core resolution to equal the guarded synthetic root; mismatch refuses before native calls. No fallback or relabeling. Native source tests with their own temporary fictional data require a guarded test profile and lab-contained scratch/cache paths; ordinary product behavior is not changed to enforce developer-only markers.

## Existing evidence and limits

[Claw guard/runtime acceptance](https://github.com/Paper-Data-Suite/pds-synthetic-lab/issues/1#issuecomment-7717000743): native Windows AMD64 Python 3.11.9, guard suite23-guard-243cf6a1598b17e7 (15/15), official suite23-official-fa2dbac5557dbb1b. [Surface guard/runtime acceptance](https://github.com/Paper-Data-Suite/pds-synthetic-lab/issues/1#issuecomment-7717550410): native ARM64 Python 3.13.17, guard suite23-guard-eb275337cf734259 (15/15), official suite23-official-de871ca52d5eff51. These are owner transcript dispositions; verify raw local receipts and installed inventories at admission. Do not repeat successful platform provisioning merely for Core. Surface marker-only root witness is not a full fixture receipt.

[Fixture registry](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/main/manifests/fixture-family.json) records starter-5c27866becadceac (x64, two classes, 20 fictional learners, 227 sealed files), native returned paper, publications, multi-producer and multi-consumer fixtures. [Claw two-year fixture](https://github.com/Paper-Data-Suite/pds-synthetic-lab/issues/1#issuecomment-7720114988) is additional accepted evidence, not a prerequisite. Reuse actual applicable local receipt; main registry can lag branch/issue dispositions. Never regenerate accepted producer datasets merely to refresh a registry. Suite #23's candidate approval does not authorize Core substitution, and its dashboard qualification does not block #260.

## Core authority and coverage audit

The following source surfaces were inspected at the pinned Core base; this is an entry-point/qualification boundary audit, not an exhaustive proof of every transitive path. Native candidate admission and bounded test review remain required.

| Surface | Authority and observed contract | Qualification disposition |
|---|---|---|
| workspace.py | Explicit root > environment > saved config > default; get_workspace_config_path uses platform-specific home/AppData/XDG | Explicit clone and isolated profile mandatory; verify resolution after guard, never use saved/default fallback |
| school_years.py / class_metadata.py | open_school_year, get_active_school_year; load_class_metadata_for_class validates class ID and exposes school_year | Reuse native existing context, verify exact year and class; no metadata fabrication or dashboard repair |
| rosters.py / classes.py | create_roster/write_class_roster and canonical readers | Existing fixture bytes are authority; ordinary legacy writer is not enrollment-history-aware |
| enrollment_history.py / _enrollment_history_storage.py | plan/commit baseline, edit/import, recovery/rebaseline and typed query; scope binds class/year/incarnation, current roster and ledger | #256 candidate-specific extension missing; use public services, deliberate failure injection only in fresh adversarial clones |
| notes_service.py / notes_storage.py | Native create/edit/read and opaque custody; historical backup probe calls native writers | Reuse genuine task fixture or add one if absent; no separate Notes store |
| standards.py / academic_periods.py / academic_period_storage.py | Core model/validation and canonical persistence | Read exact existing native profile/calendar; add missing data only through supported writers |
| routes.py / route_registrations.py / registry_services.py | Core route and academic registry authority, producer-owned manifest lineage | Read existing registered routes and publications when present; never fabricate producer content; no new #257 kind |
| teacher_menus.py | Shared Notes and classroom entry points, explicit context and return | Preserve #256 accepted human review; installed mechanical smoke for exact candidate, no redundant manual review absent UI change |

Known separate concern: #261 owns Cloud Files versus redirected enrollment-path custody and roster-writer adoption. Lab remains non-sync and strict. #257 owns new academic evidence vocabulary. Neither is an adoption-specific product change.

## Qualification-tool disposition

| Existing tool or group | Observed boundary | Disposition for #260 |
|---|---|---|
| run_tests.ps1; .github/workflows/ci.yml; pyproject.toml | pytest, Ruff, strict mypy on entire repo, diff hygiene; hosted package smoke | Reuse command parity with guarded source-test environment and bounded temp/cache; no manual hosted CI |
| scripts/qualify_issue242_installed_artifacts.py; issue242_installed_acceptance.py | exact Git archive, temp venvs; installed -I and distribution/entrypoint checks, fictional class/roster | Reuse build/payload and native test patterns, not unguarded invocation; relocate scratch/profile and review child env |
| scripts/verify_v067_release_artifacts.py; verify_v067_installed_acceptance.py | historical package/version and installed smoke | Reuse applicable inventory and metadata checks; not proof of #256 candidate or permission to relabel |
| scripts/notes_240_wheel_smoke.py; verify_issue237_installed_teacher_terminal.py; qualify_issue232_installed_opener.py | temp fixtures and installed/source-origin checks | Reuse bounded probes under current guard, only relevant missing coverage |
| scripts/qualify_released_consumers.py | _sanitized_environment removes PYTHONPATH but inherits remaining os.environ; optional work-root or temp; creates venvs | Not standalone Lab authorization; review child env, source/artifact pins, explicit lab root and profile before use; existing official runtime preferred |
| scripts/qualify_issue244_notes_backup.py | inserts repository source into sys.path, accepts caller work-root, creates native fictional Notes; Suite child sets explicit PDS_WORKSPACE_ROOT but inherits other settings | Not an installed Core provenance probe; retain native backup recipe, adapt only under shared guard/profile; block direct use for new qualification |
| scripts/qualify_core242_candidate.py | historical branch/candidate gates and scoped static checks | Historical evidence only; use current exact branch and full mypy parity |
| scripts/qualify_issue232_production_windows_open.ps1 | accepted arbitrary TargetPath, hashed actual source, injected source checkout into Python import path | Retired fail-closed in this slice before target access. Historical source preserved at pinned parent; never re-run on production |
| scripts/qualify_issue232_windows_viewer_alias.ps1 | accepted arbitrary TargetPath, created junction under inherited LOCALAPPDATA, hashed selected file | Retired fail-closed in this slice before target access. Future viewer acceptance requires reviewed synthetic target and lab-owned profile, not arbitrary input |
| scripts/qualify_issue232_windows_viewer_lifecycle.py; historical focused/artifact gate PowerShell | temporary viewer fixtures, local alias/cache paths | Review actual invocation and isolated profile/containment before reuse; do not launch arbitrary viewer targets |

Historical docs and evidence are preserved, not retroactively edited to change their reported outcomes. In particular any earlier real/OneDrive viewer, Notes sync, production probe or acceptance command is superseded for future test execution. Existing scripts not specifically audited here are not admitted by this matrix. #257/#258/#261 must use this policy for new runs; old D2/D3 receipts remain historical evidence, not current candidate admission.

## B — build/admission specification

1. Freeze clean exact Core source and tree after A. Build wheel/sdist from Git archive, using separate reviewed build profile and pinned/recorded build tools. Run repository-wide pytest, ruff check ., mypy ., whitespace and hygiene; capture complete case inventory and actual skips. No source shadowing for installed probes. Use lab-contained build/temp/cache paths and separate source-test profile. No production accesses or CI trigger needed.
2. Verify wheel filename, metadata, entrypoints, RECORD, exact runtime files vs tracked source (including package data), hashes and source receipt. Candidate keeps version 0.6.7 unless #258 later promotes it; never overwrite the official wheel. Preserve original official runtime and receipts.
3. Lab's suite23_runtime.py has Suite-specific contract/approval, native architecture checks, profile_guard, verify_installed and official custody verification; lab_fixture.py and candidate_runtime.py have Meridian-specific pins and plans. Reuse patterns via a separate Core-specific contract and reviewed Lab-owned controller, not by changing their existing approved pins or calling them as if Core were Suite/Meridian. Proposed receipt status CORE260_SOURCE_WHEEL_PASS with exact commit, tree, wheel_sha256, source test counts, runtime inventory and build-tool identity; Lab owner must agree actual admission schema, approved lab-relative artifact paths and source receipt digest. No candidate approval based on version string.
4. Separate noneditable candidate venv on each device, same Core wheel, seven exact companion official wheels where compatible. Verify native PE/sysconfig/IsWow64Process2, all distribution identities/ownership/RECORD/direct_url, pip check, explicit guarded root and official-runtime preservation. Record transitive dependency inventory, do not assume matching minor/platform dependencies. If companion incompatibility, report blocked; no forced resolution or managed Suite admission. Do not repeat official install/preflight if existing local receipt is authenticated and applicable.

## C — proposed bounded native witness

Use a new marked clone of starter or compatible native fixture on each architecture; on Surface use an already verified compatible native fixture if available, otherwise generate only the missing minimal Core context through native APIs. Do not copy another device's admission receipt. The Lab owns recipe/registry and clones; Core owns native semantics and probe. Freeze actual selected class/year/incarnation and existing fictional IDs before any mutation; record expected results independently. Proposed minimum scenario (names illustrative, bind actual fixture IDs in recipe):

| Witness | Expected |
|---|---|
| Read original class/year/roster/profile/calendar, native Notes and routes where present | Exact native identities; record unavailable fixture coverage, not false PASS |
| Baseline preview, cancel and reobserve | No ledger write or unrelated state change |
| Confirm explicit baseline for class with >= 3 fictional students | Exactly one finalized baseline; no retroactive dates |
| Remove one chosen existing student via reviewed edit; add another distinct fictional ID or reviewed import where supported | One finalized transition per actual membership change, correct current roster; repeat/no-op/cancel no new history |
| Query retained, removed, new and never-observed IDs | current, historically_verified, current, unknown respectively; requested year/incarnation bound |
| Wrong year, absent history, stale proposal, legacy divergence | Typed unknown/conflicted or explicit refusal as specified by #256; no incorrect certification |
| Pending preparation and reviewed recovery/rebaseline; exact finalized-pending cleanup | Use separate native/injected adversarial clones, no guessed intent or automatic rollback, no stale-lock breaking; validate final lineage |
| Reopen/restart, exact byte and state readback | Sealed original unchanged; all unrelated class/work/producer bytes unchanged; only authorized clone changes |

Detailed case counts and IDs are frozen after exact fixture selection; no assertion of unexecuted results. For deterministic recipe, stable fictional IDs/expected counts are recipe-owned; timestamps and operation IDs from native services are recorded, not forged. Deliberate malformed records/fault injection only in separate adversarial clones and never represented as valid native data. Prefer reuse of existing #256 D1 tests for boundary semantics, copy only reviewed probes to installed witness location; no source package imports. Full native physical repeat not required for unchanged UI. Guard negative tests use harmless fictional canaries, not actual production path or account.

## D — acceptance and handoff

Keep one bounded receipt per platform with source SHA/tree, wheel and receipt digests, Lab revision, guard/runtime/fixture/run IDs, actual native architecture, package and dependency fingerprints, case-level PASS/FAIL/BLOCKED with reasons, exact intended changes and before/after sealed inventory. Preserve prior failures and accepted artifacts; retry only affected gates. Publish sanitized summary and native fixture recipe in shared registry, not raw host paths. Close #260 only after required reviewed documentation, native fixture, candidate-specific receipts and handoff accepted. No release, production install, dashboard work, or #261/#257 implementation authorized by this document.

### Dual-native evidence

The original [source qualification](https://github.com/Paper-Data-Suite/pds-core/issues/260#issuecomment-7792807964) used Core `dcdf28c8128c91018833eed85f1ffd05c3c5d4ba`, tree `ff2cd14049d336a0c61102ff7a1a82ce5bb55662`. B1-R4 ran `core260-source-352bf2cc3ab5398d` and `core260-source-bfc839d3f66c6412` on win-amd64. Of 3,957 tests, 3,933 passed and 24 skipped with zero failures or errors. Individual skip reasons are absent from the summary. Ruff, mypy and packaging passed. Both B2 environments used this same 419,333-byte development wheel. Version 0.6.7 alone cannot identify it.

| Input | SHA-256 |
| --- | --- |
| Candidate wheel | `85da3eaf06b185b8a4ccb5063c31463df043da39925d92a2d786e067f5d66deb` |
| Original build receipt | `91f7385c44bb0ab164d0a4479a5f93e025cf8f106645ea234f607c2341346731` |
| B2 contract | `50d503729b36bef5b97b0c440b31bc9b2faf99821d74c606a0a23327ef9226ba` |
| C recipe | `abc154cfd02404e2f4053f6f5093cb4ef198900a01960fec126d3e7cc68d776d` |
| C semantic probe | `915459445cc7791c632ba759b6b240d6d535332a756eed943351651b43dcef9d` |
| Core260-C.py | `779b8d1528ce7ba11f82cd796d252d5e44993891636e51521b49d3fef7b112fa` |

The [pinned Lab contract](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/bf0acc5b70e88c7d226f012e8cfc3ac0f2c21ac4/manifests/candidate-runtime-core260.json) gives the seven companion wheel hashes, official runtime identities and fixture sources. Use the candidate wheel in place of the official Core pin only in the isolated candidate environment. Both environments passed pip check and matched the 113-file Core payload. Transitive dependencies were recorded per runtime without a common hash lock.

#### win-amd64

- [B2 receipt summary](https://github.com/Paper-Data-Suite/pds-core/issues/260#issuecomment-7794448256) · Claw, Python 3.11.9, pip 24.0, cryptography 46.0.7
- Guard `suite23-guard-243cf6a1598b17e7`, fixture `suite23-dashboard-45358a4d79a80300`, runtime `core260-candidate-bb52f2fc56db80c8`
- Runtime inventory SHA-256 `8c5352f93c29e3e98ec5fdaaaa96751f796474d8a6ca7c68cfa4453c894e5add`
- Sealed fixture before and after, 275 files, SHA-256 `e53a347ca28333c15c765c782731f4eba3823174440543c02fe6c0329db42c0e`
- Normal clone after, 278 files, SHA-256 `186dc5fbdd5b8c6386c2891b440141ff7a515fc2eaf52125693fa9d8404206ed`
- Receipt ZIP, 300,959 bytes, SHA-256 `59fd7cc07203a10bf5ca31c48df505de670edc854f13efde073b115fb97788b7`

#### win-arm64

- [B2 receipt summary](https://github.com/Paper-Data-Suite/pds-core/issues/260#issuecomment-7794784194) · Surface, Python 3.13.17, pip 26.2.2, cryptography 46.0.3
- Guard `suite23-guard-eb275337cf734259`, fixture `suite23-dashboard-41e71bed8dc4ae22`, runtime `core260-candidate-119a23d8f34c0b9a`
- Runtime inventory SHA-256 `0566e48c9e22dc980db9a3a79e26f56fa5e1a9d07230190d02be8ce495b83430`
- Sealed fixture before and after, 275 files, SHA-256 `c92498d8e2adfb729caf5c27fa0289d7120727227a41ad8f7467802fa28847df`
- Normal clone after, 278 files, SHA-256 `17e3cf9a48f944146a275b55c99dd1e0e090c85b1553ec16c782795b6ba5bf9f`
- Receipt ZIP, 301,246 bytes, SHA-256 `639e2d288fa6decfde8994e52a8534a8218297e94a115c38f8bc3fba1cf38ec9`

#### Slice C results

Both platforms passed every row. Prefix each run suffix with `core260-c-`. Each ZIP passed CRC and exact membership checks with 26 receipts, 24 verified hash links, eight inventory comparisons, 56 successful named checks and 20 unchanged refusal or no-op snapshots. Readbacks reported zero workspace and profile writes. The official and candidate runtimes stayed unchanged.

| Case | Claw | Surface | Verified result |
| --- | --- | --- | --- |
| normal | e7034ce9fdd5fe8f | 3390956180f746ac | Baseline and two transitions. Removed lab101 is historically verified, added lab199 is current and lab198 is unknown. Only class 1 roster and history changed. |
| stale | 244cf43fa46b56a3 | edd8add7fd806caf | Intervening removal retained. Stale proposal refused. |
| legacy | 3e0f67becdf83624 | abade7fa5adcd6da | Rebaseline records one gap without inventing a transition. |
| pending-before | 7aec9033c2674b4e | 90d1e957bbef0e87 | Original roster retained. Pending bytes archived exactly and one gap recorded. |
| pending-after | d2fde331c2ac7c45 | 1d3335aecfd3f681 | Changed roster retained. Pending bytes archived exactly and one gap recorded. |
| finalized-pending | c21b44e568e12812 | 19492557252fcd89 | Confirmed cleanup preserves the finalized transition with zero gaps. |
| scope-missing | 3b4d220627eb561f | 4eb4bf1470c3e70b | Missing class metadata yields unknown membership and unavailable integrity. |
| scope-incarnation | 92fa106896c8ba27 | 533ae7d9d75108f6 | Changed class identity yields conflict. Both scope cases preserve the original ledger. |

#### Operator and registry handoff

1. Reuse the accepted receipts. For a separately approved fresh qualification, verify the wheel, receipt, native B2 runtime, guard and sealed fixture above. Pin [Lab C](https://github.com/Paper-Data-Suite/pds-synthetic-lab/tree/0a950d5ffe871b1b5a1c87d5aa561e9fba0397dc) at tree `0dd5a2463b368df183f28766e699a8c73c8a060e` and verify the retained wrapper hash.
2. The recorded invocation was `python -I -B -u Core260-C.py --architecture ARCH` using the full native acceptance interpreter path and the platform key above. The controller verifies admission and uses fresh marked clones. Preserve failed runs and stop on mismatch. Keep raw receipts in Lab custody.
3. For reuse, follow the [Lab custody instructions](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/b3822c8536c19f55dee86b647990bc610e4cec1a/docs/core260-enrollment-history.md). Verify the marker, seal, registration, inventory and matching native runtime before using a fresh marked clone with an isolated profile. Never modify a sealed seed or replay the one-time D controller.

### Registered enrollment-history fixtures

Core accepts the [Lab handoff](https://github.com/Paper-Data-Suite/pds-core/issues/260#issuecomment-7894595632) for both normal runs. The [registry](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/b3822c8536c19f55dee86b647990bc610e4cec1a/manifests/fixture-family.json) at `b3822c8536c19f55dee86b647990bc610e4cec1a` records the following fixtures. Each linked record binds the original C ZIP, parent fixture, native runtime, marker, seal, registration and parity receipts.

| Platform | Sealed fixture | Verification clone | D ZIP SHA-256 |
| --- | --- | --- | --- |
| win-amd64 | [core260-history-e7034ce9fdd5fe8f](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/b3822c8536c19f55dee86b647990bc610e4cec1a/manifests/verified/core260-history-e7034ce9fdd5fe8f.json) | `core260-d-e7034ce9fdd5fe8f` | `5459cd59ac42e2a67003724c9dcf87946134740d294d1a3aaffad2ba8a1b14d4` |
| win-arm64 | [core260-history-3390956180f746ac](https://github.com/Paper-Data-Suite/pds-synthetic-lab/blob/b3822c8536c19f55dee86b647990bc610e4cec1a/manifests/verified/core260-history-3390956180f746ac.json) | `core260-d-3390956180f746ac` | `844ab97128e27ba66319ad22161c57a76c2c6df258d994a31381443232f9d420` |

Lab independently verified both D bundles using controller revision `fcceb066db265d6cec267df6167957933a66db7f`. Core compared both committed records with the accepted C evidence. Each source, sealed seed and fresh clone has the same platform-specific 278-file inventory, with separate marker hashes. Lab reported all 12 membership observations matched, one baseline and two finalized transitions, zero coverage gaps and no pending or abandoned records.

Keep all 14 adverse runs evidence-only. Retain the original runs, parent fixtures, seals, runtimes, receipts and ZIPs. Only the named D verification clones and matching profiles are initial cleanup candidates after closeout and identity and dependency checks. No cleanup is part of this change.

[Core #261](https://github.com/Paper-Data-Suite/pds-core/issues/261) can use the reviewed cases for roster-writer planning. Cross-module writers and sync behavior remain outside this qualification. [#257](https://github.com/Paper-Data-Suite/pds-core/issues/257) retains publication vocabulary decisions. [#258](https://github.com/Paper-Data-Suite/pds-core/issues/258) retains release and installed compatibility checks. Source merge, Suite managed admission and publication remain separate decisions.
