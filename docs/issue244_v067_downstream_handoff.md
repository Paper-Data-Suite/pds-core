# Core v0.6.7 downstream handoff

**Official release:** [v0.6.7](https://github.com/Paper-Data-Suite/pds-core/releases/tag/v0.6.7)

**Tag target / source commit:** `0431ecb992898772f150dbda761c411f00a7ec21`

**Source Git tree:** `f97b9d07f543953509e423431084060454013bc5`

**Wheel:** `pds_core-0.6.7-py3-none-any.whl`

**Wheel SHA-256:** `f2e6cc3ce38683a9eb574782a6f61369be0f237ed4d19dd3e6a3fd55596dd0dd`

The official release also supplies the sdist, `SHA256SUMS.txt`, and
`RELEASE-SOURCE.txt`. The downloaded assets matched the GitHub release
digests and the checksum file. The wheel and sdist passed isolated installed
acceptance from the exact merged source. Core remains Python >=3.11 with no
new runtime dependency or console-script rename.

## Public Core additions

`pds_core.teacher_experience/1` advertises exactly seven implemented tokens:

| Capability | Public boundary |
| --- | --- |
| `terminal.header.v1` | `TeacherScreenHeader`, `render_teacher_header`, `print_teacher_header`; green ANSI only when supported, with plain fallback |
| `terminal.notes_command.v1` | Prompt-scoped `parse_shared_teacher_command`; no interception of data, confirmation or pause input |
| `notes.records.v1` | Workspace-native `notes_records`, `notes_storage`, `notes_service` under `.pds/notes/v1/` |
| `notes.menu.v1` | `run_notes_tasks_menu` callable in-process menu |
| `notes.cli.v1` | `pds-core notes` noninteractive commands |
| `classroom.roster_edits.v1` | Guarded individual add/edit/remove roster previews and commits |
| `classroom.menu.v1` | `run_workspace_classroom_menu` callable in-process menu; Core option 6 and direct CLI parity |

`notes.portability.v1` remains reserved and absent. The separate public
`pds_core.provider_diagnostics.diagnose_selected_core_provider()` selects one
exact advertised owner by metadata before loading its factory. It returns a
bounded diagnostic and a validated profile on success; it neither invokes
attention nor authenticates the publisher or authorizes a workspace.
Existing public APIs and producer-owned academic authority remain intact.

## Released-consumer compatibility

The exact official Core wheel was independently qualified against these
authenticated current release wheels. All six passed wheel metadata, isolated
installation, `pip check`, existing Core public contracts, and CLI probes:

| Consumer | Released version | Declared Core range |
| --- | --- | --- |
| ScoreForm | 0.13.0 | `>=0.6.5,<0.7` |
| Quillan | 0.10.6 | `>=0.6.5,<0.7` |
| Concord | 0.3.4 | `>=0.6.6,<0.7` |
| Meridian | 0.4.3 | `>=0.6.5,<0.7` |
| Vitrine | 0.4.0 | `>=0.6.6,<0.7` |
| Paper Data Suite | 0.1.0 | `>=0.6.3,<0.7` |

These are ordinary dependency and existing API compatibility findings. Suite
v0.1.0's managed backup and application-composition admission remains pinned
to exact Core 0.6.3. The Core release does not update Suite's manifest, prove
new feature adoption by a consumer, or qualify a new exact Suite composition.
Portia has no published wheel in this matrix.

## Adoption work

- **Suite #21:** Raise the Core floor to `pds-core>=0.6.7,<0.7` in a newly
  qualified Suite composition before using the public exact-owner diagnosis.
  Authenticate each intended provider wheel and select its exact entry-point
  identity and distribution; retain Suite's separate workspace authorization,
  privacy, read-only callback and explicit attention invocation gates.
- **Suite #53:** Admit the exact Core release, invoke the public Workspace &
  Classroom Management menu, and revalidate Suite workspace, year and class
  context on return. Preserve Core as the roster and Standards authority.
- **Suite #54:** Admit the exact Core release, expose Notes & Tasks from
  Teacher Home using public services and menu, and preserve prompt-scoped
  `:notes`, personal-Task separation and conflict refusal. Notes remains in
  the selected shared workspace. The owner waived a dedicated physical Notes
  sync trial; do not claim it was performed or promise provider conflict
  resolution.
- **ScoreForm, Quillan, Concord, Meridian, Vitrine and Portia:** Each module
  may opt into the terminal and callable-menu APIs after its own installed
  qualification. Verify context refresh, local shortcut collisions (especially
  Quillan `N`/`W`), plain-text fallback and producer-owned record boundaries.
  Published compatibility with existing Core APIs does not establish adoption.

No downstream repository was modified by Core #244. The Core release and
capability tokens are available now; the Suite and producer integrations above
remain independently owned work.
