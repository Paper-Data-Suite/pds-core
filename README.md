# PDS Core

PDS Core contains shared contracts and infrastructure for Paper Data Suite
modules.

Shared responsibilities include:

- identifier validation;
- strict PDS2 page-locator payload parsing and canonical serialization;
- generic PDS2 routing identity and registration models;
- deterministic module-qualified route/path construction;
- explicit and installed module-profile registration with page dispatch;
- version 2 generic scan-failure metadata and append-only resolution events;
- generic opening of existing local files and directories in the system viewer;
- active scan intake, source retention, and routing review contracts;
- workspace-root conventions.

Core also provides school-year-qualified Academic Period references; validated
immutable Academic Period and calendar-revision models; exact dictionary
conversion; whole-calendar hierarchy and cross-revision validation; canonical
immutable workspace revision storage with explicit current-revision pointers;
expected-revision write protection; strict validated loading and deterministic
school-year and revision listing; pure hierarchy and date queries; and exact
school-year-qualified reference resolution.

No Academic Period Calendar or default periods are created automatically.
Class-period use and Grade-item membership remain Meridian-owned. Bounded CLI
audit and conservative derived-catalog repair are implemented.

Core also provides revisioned Academic Work Registration records with durable
identity through `ModuleWorkRef`, exact dictionary conversion, canonical
neutral registry persistence, strict current and historical loading, and
append-preserving registration history. Registration does not publish results
or create Grade or Academic Period membership. Core's stable producer-facing
registry services add idempotent initial registration, explicit complete-state
metadata updates, service-owned revisions and timestamps, and structured
conflict or partial-success reporting.

Core also provides typed immutable Publication Records for academic-result and
intervention record sets. The neutral registry preserves stable record-set
identity and revisions, shared discovery capabilities, safe workspace-relative
producer manifest paths, exact SHA-256 manifest binding, explicit
supersession, and separate immutable withdrawal records. Producer manifests
remain authoritative, and publication does not imply Grade inclusion or
Academic Period membership. Intervention publications require no Academic Work
Registration. Core's producer-facing services calculate manifest digests,
orchestrate first publication and explicit supersession, reconcile exact replay, preserve
withdrawal, and provide stable canonical retrieval. Strict storage writers
remain non-idempotent, while exact service replay creates no duplicate registry
entry. Contradictory logical-revision reuse is an integrity failure, and replay
never restores a withdrawn publication. Producer manifests remain authoritative.

Optional, manifest-specific producer reader-contract metadata is documented in
[docs/publication_reader_contract_metadata.md](docs/publication_reader_contract_metadata.md). Core validates these
declarations but never imports readers, authorizes evidence access, or
decides Meridian/Vitrine compatibility. The same API supports future
Portia intervention publications without Academic Work Registration.

Core provides a disposable SQLite discovery catalog at `registry/catalog.sqlite`.
Callers rebuild it explicitly from bounded canonical Core JSON records and use
typed, read-only queries. It may be deleted at any time and is never authoritative:
catalog rows cannot create, revise, select, supersede, or withdraw canonical
records, and a missing, stale, locked, malformed, or corrupt catalog does not
invalidate those records. Rebuild does not open producer manifests or crawl
producer work directories. Registry audit, catalog repair, producer-contract
fixtures, and integration/recovery documentation are included in v0.6.0.

PDS Core is intended to be used by:

- `pds-scoreform`
- `pds-quillan`
- `pds-concord`
- `pds-portia`
- `pds-meridian`
- `pds-vitrine`

This list states intended consumption, not completed sibling integration.
Canonical Core JSON and producer-native records are authoritative; the SQLite
catalog is derived. Grade and reporting policy remain outside Core.

The accepted Core v0.6.1 grouping-signal architecture is documented in
[`docs/grouping_signal_set_v1.md`](docs/grouping_signal_set_v1.md) and
[ADR 0004](docs/decisions/0004-adopt-neutral-grouping-signal-interchange.md).
Typed grouping-signal models, strict structural validation, deterministic
canonical JSON, human-editable one-dimension CSV conversion, immutable neutral
exchange storage with canonical-byte SHA-256 binding, and workspace-aware exact
class/roster diagnostics are available beginning with pds-core v0.6.1. Existing
consumers that do not use grouping signals may continue to declare
`pds-core>=0.6,<0.7`; consumers that require this interchange must declare
`pds-core>=0.6.1,<0.7`.

## PDS2 Routing Identity API

PDS Core implements strict PDS2 payload parsing and serialization in
`pds_core.pds2`. Parsing accepts the required `m`, `c`, `w`, and `r` fields in
any order and returns a validated `RouteLocator`; serialization emits the
canonical compact form:

```text
PDS2|m=<module_id>|c=<class_id>|w=<work_id>|r=<route_id>
```

The payload is ASCII-only, contains exactly those four fields, and has a hard
limit of 256 bytes. PDS1 and OMR1 are not supported.

PDS Core also implements the generic PDS2 routing identity and registration
API in `pds_core.routing_models`, including `ModuleWorkRef`, `RouteLocator`,
`ModuleRecordRef`, `RouteRegistration`, and the runtime-only
`RouteResolution`. Exact mapping conversion, shared registration statuses, and
JSON-safe module details validation are included.
`pds_core.route_ids.generate_route_id()` provides non-semantic,
collision-resistant route IDs using standard-library secure randomness.
Module-qualified work roots use
`classes/<class_id>/modules/<module_id>/work/<work_id>/`. Route registrations
are created and loaded through `pds_core.route_registrations` at deterministic
paths beneath each work root. Creation is exclusive and never overwrites an
existing route; loading requires the persisted locator to match the requested
locator exactly.

See [`docs/pds2_payload_contract.md`](docs/pds2_payload_contract.md) for the
payload grammar, limits, public API, and error contract. See
[`docs/routing_identity_models.md`](docs/routing_identity_models.md) for
identity composition, serialized shapes, validation rules, and ownership
boundaries. See
[`docs/module_qualified_workspace.md`](docs/module_qualified_workspace.md) for
the implemented workspace paths, safe module-owned descendants, persisted
registration behavior, and runtime resolution contract.

PDS Core also implements runtime module profiles and per-page dispatch in
`pds_core.module_profiles` and `pds_core.module_dispatch`. Applications may
register profiles explicitly or discover zero-argument providers from the
`paper_data_suite.modules` Python entry-point group. Core contains no
hard-coded ScoreForm, Quillan, or Concord imports, never derives an import path
from a QR module value, and rejects unknown module IDs explicitly before route
registration lookup. Mixed-module batches preserve page order and isolate
expected failures. See
[`docs/module_profiles_and_dispatch.md`](docs/module_profiles_and_dispatch.md)
for the public profile, registry, discovery, compatibility, and dispatch
contract.

Core also defines the separate `paper_data_suite.module_operations` provider
family for bounded module-owned readiness and teacher-attention reports.
Metadata/profile inspection reuses Core provider diagnostics and never invokes
readiness or attention implicitly; capability invocation is explicit and
failure-isolating. See
[`docs/module_operations.md`](docs/module_operations.md) for the normative
contract and [`docs/provider_diagnostics.md`](docs/provider_diagnostics.md) for
provider-profile diagnostic semantics. Operations-provider presence does not
imply launchability, routing, publication support, or suite qualification.

PDS Core implements routing failure and resolution schema version `"2"` in
`pds_core.scan_failure_metadata` and `pds_core.scan_resolution_metadata`.
Failure files are immutable and created exclusively at
`scans/review/<failure_id>.json`; resolutions append separately at
`scans/review/resolutions/<resolution_id>.json`, and several resolutions may
reference one failure. Shared metadata contains no universal student or
assignment fields. It stores raw payload separately from an optional validated
`RouteLocator`, and accepts an optional validated `ModuleRecordRef` target.
See
[`docs/scan_failure_resolution_metadata.md`](docs/scan_failure_resolution_metadata.md)
for exact schemas, dispatch mapping, linkage checks, and module ownership.

### Shared Menu Navigation

PDS modules should use `pds_core.menu_navigation` for teacher-facing controlled
prompts that support `B. Back`, `M. Main Menu`, and `Q. Quit`. Modules should
catch `ReturnToMainMenu` at their main-menu boundary and `QuitPDS` at their
top-level interactive entry point. The module handles parsing, labels, hints,
and unwind signals; it does not handle screen clearing, app headers, or
workflow logic.

Module-specific scoring, tagging, PDF layout, and reporting logic should remain in the module repositories.

Module wrappers can use `pds_core.local_open.open_local_path(...)` to ask the
operating system to open an existing local file or directory in its default
application. The helper rejects URLs and never modifies authoritative source paths or bytes.
On Windows, opening sufficiently deep paths may create a short per-user
directory junction alias for the default-viewer handoff; see
[Core v0.6.6 release notes](docs/releases/v0.6.6.md).

### Teacher-Experience Contract and Source APIs (Core #236–#242)

The [accepted v1 contract](docs/teacher_experience_contract_v1.md),
[ADR 0005](docs/decisions/0005-adopt-versioned-teacher-experience-public-interfaces.md),
[conformance vectors](docs/teacher_experience_conformance_v1.md), and
[adoption guide](docs/teacher_experience_adoption_v1.md) define the public
integration and independent consumer qualification boundaries.

The merged source implements all seven non-reserved capability tokens:
`terminal.header.v1`, `terminal.notes_command.v1`, `notes.records.v1`,
`notes.menu.v1`, `notes.cli.v1`, `classroom.roster_edits.v1` and
`classroom.menu.v1`. Notes & Tasks lives in the selected shared workspace
at `.pds/notes/v1/`, not OS-local private storage. Access follows workspace
and sync-provider permissions; local revision checks do not guarantee
cross-device locking. No separate Notes portability capability is advertised.

The public classroom menu and Core option 6 reuse guarded Core services;
`pds-core workspace menu` is interactive-only, and supported mutations
also have direct noninteractive CLI parity. Existing local navigation and
producer record ownership remain intact. Core #249 also adds
`diagnose_selected_core_provider` for exact-owner provider diagnosis
without loading unrelated factories or invoking attention.

**These APIs are available in the verified v0.6.7 release wheel.** Their
availability does not establish consumer adoption or a Notes-specific
cross-device synchronization trial. The owner waived that physical trial;
deterministic Notes safety and actual Suite backup/restore inclusion passed.

## Current Status

Core v0.6.7 is the latest published Core release (Core #244, PR #254).
Core v0.6.6 remains an immutable historical release and qualification baseline.

The new Windows local-viewer handoff uses short per-user junctions for deep PDF, HTML and folder paths, preserving canonical source bytes. See [published v0.6.6 release notes](docs/releases/v0.6.6.md).

## Installation

Core v0.6.7 requires Python 3.11 or newer. Install the exact verified wheel from the [published GitHub Release](https://github.com/Paper-Data-Suite/pds-core/releases/tag/v0.6.7) and check its SHA-256 against the release assets. See the [v0.6.7 release notes](docs/releases/v0.6.7.md) and [downstream handoff](docs/issue244_v067_downstream_handoff.md).

Existing consumers may retain compatible `pds-core>=0.6,<0.7` dependency ranges. Consumers adopting the new teacher-experience or exact-owner diagnosis APIs should require `pds-core>=0.6.7,<0.7` and perform their own installed qualification. Suite v0.1.0's exact managed composition remains Core v0.6.3 until Suite separately updates it. No file or workspace migration is required.

## Development Validation

All development and qualification must use fictional data under the shared
[PDS Synthetic Lab adoption policy](docs/synthetic_lab_adoption.md). Never
access production workspaces or student files for testing, even read-only.
Historical acceptance instructions do not override this policy. Run local
validation only in a reviewed lab-contained test profile and environment.

Run the complete local validation sequence from the repository root with:

```powershell
.\run_tests.ps1
```

GitHub Actions also validates pull requests and pushes to `main` on Windows and
Ubuntu across Python 3.11 through 3.14. The CI matrix runs the complete pytest
suite, Ruff, strict mypy, and repository-hygiene checks. A separate bounded job
builds the wheel and source distribution and verifies the installed wheel from
outside the source checkout.

Core v0.6.7 is distributed through its verified GitHub Release. This release
does not publish to PyPI. Earlier Core release assets remain preserved.

Active implementation guidance begins with
[`docs/pds2_module_integration.md`](docs/pds2_module_integration.md). The
separate [`docs/academic_registry_integration.md`](docs/academic_registry_integration.md)
covers producer and consumer publication, and
[`docs/academic_registry_recovery.md`](docs/academic_registry_recovery.md)
covers conservative audit and recovery. The
[`migration_plan.md`](migration_plan.md) file is retained only as a superseded
historical PDS1/OMR1 plan and is not current guidance.

See [`docs/pds2_payload_contract.md`](docs/pds2_payload_contract.md) for the
active QR payload text contract. The earlier
[`docs/qr_payload_and_routing_contract.md`](docs/qr_payload_and_routing_contract.md)
is retained only as a superseded historical design record.

See [`docs/roster_workspace_contract.md`](docs/roster_workspace_contract.md) for the shared roster and workspace contract.

Guarded full-roster import preview and stale-state commit semantics are documented in the same contract and exposed through `pds_core.roster_imports`.

See [`docs/active_scan_contract.md`](docs/active_scan_contract.md) for the
defined active scan intake, retained source, routing review, failure metadata,
and provenance contract. Source retention, PDS2 routing and dispatch, immutable
version 2 failure records, strict loaders, and append-only linked resolutions
are implemented. Image decoding, PDF splitting, module-owned evidence, and
downstream Review adoption remain module work; legacy `scans_archive_*`
behavior is preserved. Starting with v0.6.4, new retained-source leaves and new `source_scan_id` values have a documented fixed maximum of 107 characters; the original selected filename remains in structured provenance, and legacy Core 0.6 retained names remain readable without migration.

See [`docs/standards_contract.md`](docs/standards_contract.md) for the shared
standards contract. PDS Core owns durable standard definitions, reusable
standards profiles, workspace standards storage, browsing/filtering helpers,
and module-neutral standards usage events; modules should store shared
`standard_id` references and keep module-specific feedback or alignment
behavior in module-owned data. The same contract preserves the historical
v0.4.0 planning audit whose implemented management surface ships in v0.5.0.

See [`docs/module_standards_integration.md`](docs/module_standards_integration.md)
for the practical integration expectations for `pds-quillan`, `pds-scoreform`,
and future modules that consume shared `pds-core` standards management.

See [`docs/standards_management_workflow.md`](docs/standards_management_workflow.md)
for the smoke-tested CLI, menu, import/export, and module selection workflow.

See [`docs/cli_menu_parity.md`](docs/cli_menu_parity.md) for the durable
teacher-menu/non-interactive CLI parity policy, complete capability matrix,
current partial-parity findings, and linked implementation follow-up.

See [`docs/workspace_management.md`](docs/workspace_management.md) for
teacher-facing workspace status, setup, validation, reset, and clean simulation
workspace workflows.

See [`docs/starter_standards.md`](docs/starter_standards.md) for the four
bundled starter standards/framework packs: AP CSP Fall 2023, 2020 NJSLS-CLKS,
2020 NJSLS-CS&DT, and 2023 NJSLS-ELA, including English 10 / English 11 /
English 12 reusable ELA profiles.

See [`docs/decisions/README.md`](docs/decisions/README.md) for accepted
architecture decisions. ADR 0001 establishes PDS2 page-locator routing,
persisted route registrations, module-qualified work identity, and the removal
of PDS1 and OMR1 support; it is implemented by v0.5.0.

See [`docs/audits/v0.6.2-suite-shell-api-audit.md`](docs/audits/v0.6.2-suite-shell-api-audit.md) for the historical Phase 1 suite-shell API audit and evidence-backed v0.6.2 scope reductions. See [`docs/releases/v0.6.4.md`](docs/releases/v0.6.4.md) for the historical #226 release, [`docs/releases/v0.6.7.md`](docs/releases/v0.6.7.md) for the current release, and [`docs/released_consumer_compatibility.md`](docs/released_consumer_compatibility.md) for exact released-consumer qualification.

## Guarded Roster Import CLI

Core's guarded complete-roster import service is available directly from the
non-interactive CLI. Preview first:

```powershell
pds-core --workspace "C:\Path\To\Paper Data Suite" roster import-preview english10_p2 .\roster.csv
```

The preview is read-only and returns two opaque values:

```text
current_state_token
candidate_state_token
```

After reviewing the diff, pass **both exact tokens** to the explicit commit:

```powershell
pds-core --workspace "C:\Path\To\Paper Data Suite" roster import-commit english10_p2 .\roster.csv `
  --expected-current-state-token "<current_state_token>" `
  --expected-candidate-state-token "<candidate_state_token>"
```

Use `--format json` on either command for deterministic machine-readable
output. If the candidate or canonical roster changes after preview, create a
new preview; Core does not bypass or silently refresh either guard. These are
advanced/direct CLI operations and do not add a teacher-facing roster menu.
See [`docs/roster_workspace_contract.md`](docs/roster_workspace_contract.md)
for the complete contract.

## Standards CLI

Teachers can type the module shortcut to open the current pds-core menu:

```powershell
core
```

The `core` shortcut opens a plain-text Paper Data Suite Core menu. Standards
Management and Workspace Settings are available from that menu. The existing
`pds-core` command remains the full CLI namespace for direct commands and
scripts, and `pds-core standards menu` remains available as the direct
standards route.

PDS Core exposes `pds-core standards` commands for inspecting, validating,
importing, exporting, and mutating the active workspace standards library:

```powershell
pds-core --workspace "C:\Path\To\Paper Data Suite" standards list
pds-core standards menu
pds-core standards show njsls-ela:RL.CR.11-12.1
pds-core standards search evidence --all
pds-core standards subjects
pds-core standards sources
pds-core standards domains
pds-core standards categories
pds-core standards profiles
pds-core standards profile create --profile-id english_12_njsls --title "English 12 NJSLS" --standard njsls-ela:RL.CR.11-12.1
pds-core standards profile replace english_12_njsls --title "English 12 NJSLS" --standard njsls-ela:RL.CR.11-12.1
pds-core standards profile add-standard english_12_njsls njsls-ela:RI.CR.11-12.1
pds-core standards profile remove-standard english_12_njsls njsls-ela:RI.CR.11-12.1
pds-core standards profile add-standards english_12_njsls njsls-ela:RI.CR.11-12.1 local-reading:close_reading
pds-core standards profile remove-standards english_12_njsls njsls-ela:RI.CR.11-12.1 local-reading:close_reading
pds-core standards profile set-standards english_12_njsls --standard local-reading:close_reading
pds-core standards profile validate english_12_njsls
pds-core standards profile show english_12_njsls
pds-core standards validate
pds-core standards validate-file ".\standards-library.json"
pds-core standards starter list
pds-core standards starter preview njsls_ela_2023
pds-core standards starter validate
pds-core standards starter install njsls_ela_2023
pds-core standards export ".\standards-library.json"
pds-core standards import ".\standards-library.json" --replace
pds-core standards add --standard-id local-reading:close_reading --code CR.1 --source "Local Reading" --short-name "Close Reading" --description "Use evidence from a text."
pds-core standards add-batch ".\standard-definitions-request.json"
pds-core standards replace local-reading:close_reading --code CR.1 --source "Local Reading" --short-name "Close Reading" --description "Use stronger textual evidence."
pds-core standards upsert local-reading:close_reading --code CR.1 --source "Local Reading" --short-name "Close Reading" --description "Use evidence from a text."
pds-core standards retire local-reading:close_reading
pds-core standards reactivate local-reading:close_reading
pds-core standards profile export english_12_njsls ".\english-12-profile.json"
pds-core standards profile import ".\english-12-profile.json" --add
```

The CLI loads `<workspace>/standards/library.json` using the normal workspace
resolution rules, or the non-mutating `--workspace` override for one command.
If the library file is missing, read-only commands treat it as an empty library
and do not create `standards/`, usage folders, workspace metadata, or module
folders.
Mutation commands write only the canonical
`<workspace>/standards/library.json`; they may create the `standards/`
directory and library file, but do not create usage ledgers or module-specific
folders.

Starter standards install optional shared definitions and reusable profiles
into the same canonical library. The bundled `njsls_ela_2023` pack contains
64 parent standards and 71 first-class lettered subskills. Its English 10 and
English 12 profiles include both kinds of record so modules can select either
by durable `standard_id`; no hierarchy schema or parent/child rollup is
implied. Subskill `short_name` values pair the parent skill with a concise,
teacher-readable description-derived label. Install merges missing records,
skips identical records, refuses conflicts by default, and requires
`--overwrite` to replace conflicting starter records. Starter install does not
record usage events.

Use `standard_id` and `profile_id` for durable Paper Data Suite references.
Teacher-facing `code`, profile titles, and sources are display fields and may
not be unique.

For an end-to-end synthetic workflow with add, profile, validation,
import/export, menu, and module API examples, see
[`docs/standards_management_workflow.md`](docs/standards_management_workflow.md).

## Module Standards Selection API

Downstream modules can use `pds_core.standards_selection` to browse and
validate standards without knowing the workspace storage path or standards JSON
shape. The helpers load missing workspace libraries as empty, read-only
libraries and do not create files or folders.

For module ownership boundaries, durable ID rules, Quillan and ScoreForm
examples, missing/deprecated standards behavior, and future-module guidance,
see [`docs/module_standards_integration.md`](docs/module_standards_integration.md).
For a compact executable-style workflow, see
[`docs/standards_management_workflow.md`](docs/standards_management_workflow.md).

Modules should store only durable `standard_id` and `profile_id` values.
Returned labels, standard `code` values, profile titles, and sources are for
teacher display only and should not be stored as durable references. Standard
selection labels use `code | short_name | source` (plus `[inactive]` when
applicable); the durable ID remains available separately as `item.standard_id`.

```python
from pds_core.standards_selection import (
    list_profiles_for_selection,
    list_standards_for_profile_selection,
    load_standards_for_selection,
    resolve_profile_standard_selection,
)

library = load_standards_for_selection(workspace_root)
profiles = list_profiles_for_selection(library, course="English 12")
standards = list_standards_for_profile_selection(library, "english_12_njsls")
selected = resolve_profile_standard_selection(
    library,
    profile_id="english_12_njsls",
    selected_standard_ids=["njsls-ela:RL.CR.11-12.1"],
)
```

The selection API is module-neutral and does not import ScoreForm or Quillan.
It validates profile-member selections with the shared standards backend and
raises `StandardsValidationError` for missing IDs, duplicates, unknown
standards, or standards outside the selected profile.

`pds-core standards menu` opens a plain-text teacher-facing management menu for
the shared workspace standards library. It distinguishes durable
`standard_id`/`profile_id` values from display fields, confirms before writing,
and does not support destructive standard or profile deletion.

Profiles group standards for reuse by storing ordered durable `standard_id`
references. `profile create` adds a new durable `profile_id`; `profile replace`
is full-record replacement and clears omitted optional metadata and membership.
`profile add-standard` appends one standard reference, and `profile
remove-standard` removes one membership reference only. It does not delete the
standard definition. The plural `profile add-standards` and
`profile remove-standards` forms validate the complete request and commit it in
one all-or-nothing write. `profile set-standards` replaces membership only,
preserves every metadata field, and clears membership when no `--standard`
flags are supplied. `profile validate`, `profile show`, `profile import`, and
`profile export` remain available. Destructive profile deletion is not
supported in v0.6.1.

Individual standard mutation commands require `code`, `source`, `short-name`,
and `description`. `add` also requires `--standard-id`; `replace` and `upsert`
take the durable ID as the positional `standard_id`. Optional metadata includes
`--subject`, `--course`, `--grade-band`, `--domain`, `--category-path`, `--tag`,
`--available-module`, `--active`, and `--inactive`. Category paths use `/`, for
example `--category-path "English Language Arts/Reading Literature/Close
Reading"`. Repeat `--tag` or `--available-module` for multiple values.

`standards add-batch <path>` reads a strict UTF-8 JSON request containing
exactly one non-empty `standards` array. It validates every definition before a
single atomic write, preserves array order, and refuses existing IDs rather
than overwriting them. Parent- and lettered subpart-shaped IDs remain ordinary
independent records: batch addition does not infer, inherit, or introduce a
hierarchy. See the workflow guide for the complete request format and a
synthetic example. Any request or write failure leaves the prior canonical
library unchanged.

`replace` is full-record replacement, so omitted optional fields are cleared.
`upsert` adds or replaces as appropriate. `retire` is non-destructive: it marks
the standard inactive and leaves the record in the library, so historical data
and profile references remain valid. `reactivate` marks a retired standard
active again. There is no destructive standard deletion command in v0.6.1.

Import and export commands are deliberately conservative. Imports validate the
entire external JSON file before writing anything. Full-library import requires
`--replace`; replacing an existing workspace `standards/library.json` also
requires `--overwrite`. Profile import supports `--add`, which fails rather
than silently replacing an existing `profile_id`. Exports refuse to overwrite
target files unless `--overwrite` is supplied. Merge/upsert import remains
future work; module-facing selection APIs are available in
`pds_core.standards_selection`.

## Academic Registry Inspection and Maintenance

Core provides bounded, scriptable inspection of the typed academic registry:

```text
pds-core academic registry status
pds-core academic registry validate
pds-core academic registry list {registrations,publications,withdrawals,locks}
pds-core academic registry show {registration,publication,withdrawal,catalog,lock}
pds-core academic registry rebuild-catalog
pds-core academic registry clear-lock
pds-core academic periods list
pds-core academic periods validate
```

Every command supports deterministic plain text and `--format json`. Validation
is read-only and aggregates independent defects across the selected scopes.
Inspection is deliberately nonrecursive: Core enumerates its documented
canonical namespaces and opens only the exact manifest paths referenced by
valid Publication Records. It does not search producer work roots for
unpublished data.

Academic Period revisions and pointers, Academic Work Registration revisions
and pointers, Publication Records, withdrawals, and producer-owned manifests
remain authoritative. `registry/catalog.sqlite` is disposable derived state;
catalog corruption or drift is never described as canonical data loss.
Producer manifests remain authoritative, and producer-specific interpretation
of manifest bodies is outside Core.

`rebuild-catalog` modifies only the derived catalog and its coordination
artifacts after canonical preflight validation. It does not repair individual
SQLite rows or modify canonical or producer records. `clear-lock` removes only
one known coordination lock selected by a stable lock ID, and requires an exact
SHA-256 fingerprint plus `--force` (unless `--dry-run` is used). Core cannot
prove that a lock is stale; the user must review and assert that operational
fact.

Cross-producer compatibility fixtures are synthetic and do not establish
production sibling integration. See the
[academic registry integration guide](docs/academic_registry_integration.md),
[recovery guide](docs/academic_registry_recovery.md), and
[v0.6.0 release notes](docs/releases/v0.6.0.md).

## Workspace Root

The PDS workspace root is the top-level folder where Paper Data Suite modules
store user data and generated working files. It is separate from the source,
installed package, virtual environment, and current working directory.

The default is:

```text
~/Paper Data Suite
```

Resolution uses this precedence:

1. An explicit runtime argument to `resolve_workspace_root(...)`.
2. The `PDS_WORKSPACE_ROOT` environment variable.
3. The saved user configuration.
4. The default above.

Saved configuration lives outside the workspace:

- Windows: `%APPDATA%\Paper Data Suite\config.json`
- macOS: `~/Library/Application Support/Paper Data Suite/config.json`
- Linux/Unix: `$XDG_CONFIG_HOME/paper-data-suite/config.json`, falling back to
  `~/.config/paper-data-suite/config.json`

For example, a workplace OneDrive folder can be saved as the normal workspace:

```python
from pds_core.workspace import ensure_workspace_root, save_workspace_root

root = ensure_workspace_root(
    r"C:\Users\teacher\OneDrive - District Name\Paper Data Suite"
)
save_workspace_root(root)
```

Consuming modules resolve the root and pass it to the module-qualified helpers:

```python
from pds_core.routes import module_work_dir
from pds_core.routing_models import ModuleWorkRef
from pds_core.workspace import resolve_workspace_root

workspace_root = resolve_workspace_root()
work = ModuleWorkRef("quillan", "english12_p4", "personal_narrative")
path = module_work_dir(workspace_root, work)
```

An explicit root applies only to that call and does not change saved
configuration. `ensure_workspace_root()` can create and validate a workspace,
including a small `.pds/workspace.json` marker and the shared baseline folders
`classes/`, `scans_inbox/`, `scans/source/`, and `scans/review/`. It does not
create module-specific data folders or files.

Use `clear_saved_workspace_root()` to forget the saved workspace preference and
fall back to the environment variable or default root. Clearing the setting
does not delete the workspace folder, `.pds/` metadata, or user data.

Teacher-facing workspace management is available from:

```text
core
-> Workspace Settings
```

The direct CLI commands are:

```powershell
pds-core workspace show
pds-core workspace set "C:\Path\To\Paper Data Suite"
pds-core workspace validate
pds-core workspace reset
pds-core workspace paths
```

`workspace show` and `workspace paths` are read-only. `workspace validate`
creates or verifies the workspace root and initializes this shared baseline
structure:

```text
<workspace>/
  .pds/
    workspace.json
  classes/
  scans_inbox/
  scans/
    source/
    review/
```

It does not create class rosters, module work roots, standards libraries, usage
ledgers, review records, feedback exports, reports, generated answer sheets,
scored results, or date-bucketed scan folders. `workspace reset` clears only
the saved preference and does not delete workspace data. See
[`docs/workspace_management.md`](docs/workspace_management.md) for the full
teacher workflow.

## Development Setup

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Run the complete validation sequence with:

```powershell
.\run_tests.ps1
```

This runs pytest, Ruff, mypy, and `git diff --check`.

## Project Policies

- See [`CHANGELOG.md`](CHANGELOG.md) for development history.
- See [`SECURITY.md`](SECURITY.md) for security and student-data guidance.
- PDS Core is available under the [MIT License](LICENSE).
