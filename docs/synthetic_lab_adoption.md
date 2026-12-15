# Core Synthetic Lab adoption — #260 Slice A

Status: source audit and implementation specification; no new Core candidate or native fixture execution claimed.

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

Current Slice A result: source authority and selected qualification entry points inspected; policy/documentation and retirement changes proposed on this branch. No new Windows execution or full source qualification yet. Next B requires exact local reconciliation and agreed Core admission contract with Lab owner.
