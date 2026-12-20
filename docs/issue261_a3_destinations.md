# #261 A3 supplement — command and destination review

Use the [A1 source pins](issue261_writer_adoption.md) and [direct writer review](issue261_a3_reconciliation.md). Line numbers below refer to those revisions. These are source decisions. No installed, owner acceptance or runtime evidence is implied.

## Declared commands

All eight pinned pyproject.toml files declare project.scripts. Core exposes pds-core through pds_core.cli:main and core through pds_core.core_menu:main. Suite exposes pds through paper_data_suite.cli:main. scoreform, quillan, meridian, concord, vitrine and portia each use their own package's cli:main. Compare with installed entry_points.txt, wheel RECORD, runtime dispatch and active capabilities during qualification. Shared classroom calls inherit Core's disposition even in a reader.

## Explicit destinations — unresolved

- Meridian #152. meridian/cli.py:2634,2684 passes csv_destination to planning_signal_export_commit_workflow.py:142–158. Core signal and receipt precede export_grouping_signal_csv. grouping_signal_csv_export.py:163–193 checks the destination and immediate parent. Exact replay and exclusive creation protect against a different existing file. They do not reserve absent canonical names. Separately report_export_commit.py:249,311,364–380 writes or verifies a file and checks existing receipt replay. Check caller restrictions for each export format. Preserve completed signal and receipt state if CSV fails.
- Concord. concord/cli_app/handlers/saved_grouping_csv.py:91–95 forwards args.output_path to workflows/class_group_arrangement_csv.py:317–347. Review digest binds grouping data. _safe_output checks ancestors and existing destinations. Exclusive create still permits a missing file in an ordinary existing directory. On write error cleanup unlinks by pathname. Check substitution before cleanup independently of initial creation.

Neither CSV helper enforces a workspace exclusion at the sink. No enrollment lock or history-state decision is apparent there. These are possible accidental writes, not observed roster changes. In separate admitted fictional clones test an external control, an existing roster, a missing roster in another class with and without history, an absent metadata target and a substituted file during cleanup. Include caller validation and all pre-export side effects in the inventory. Owners should reject reserved destinations before publication and retain competing files. Do not route export bytes through an enrollment writer.

## Derived targets reviewed

- Concord workflows/artifact_assembly.py:446,552,708 scopes assembly to module work. student_feedback_distribution_storage.py:697–724,844,1036 checks workspace overlap and installs without replacement. Those checks do not establish CSV export coverage.
- Vitrine paper_reflection_pdf.py:31–55,75–104 derives the template from class/module/work identity and replaces the PDF. portfolio_presentation_package.py:470–545,620 limits rollback to staging. No enrollment publication identified in these operations.
- Portia storage/io.py:56,113,153 alone cannot establish ownership. storage/repository.py:273–309,496–540 uses storage/paths.py:26–43 for Portia work. workflows/migration_commit.py:829–878 builds work record, representation, history, certificate and transition targets. workflows/event_migration_commit.py:469 starts from a work manifest. capture/batches.py:258–279 removes a module lifecycle lock after content comparison. These are module targets under valid identities, not enrollment history recovery.

## Decisions for producers

Core owns the reviewed state check under the roster lock. Keep legacy semantics isolated. ScoreForm #232 must cover injected aliases, missing-roster generation and metadata-first interruption. Quillan #432 needs roster-first pair handling and ownership-safe cleanup before activation. Suite #74 needs per-class revalidation, KEEP and explicit partial completion. For each, refuse unsupported pairs before the first write. Existing independent file commits cannot guarantee pair integrity. Require an agreed capability, never version-only selection.

Keep A3 open for remaining generic dispatch and maintenance paths, installed manifest comparison and owner responses. No blanket read-only designation for any application.
