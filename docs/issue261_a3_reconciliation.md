# #261 A3 — direct writer reconciliation

A2 operator archive SHA-256 `f01f6f83e6b67f0ea30f200f45a22a564aa681eb11a9b8f79ca24bb1ca0cba6e`. Eight pinned source trees; source scan PASS only. This supplement to [A1](issue261_writer_adoption.md) records direct-call review of identity search output, not exhaustive semantic reachability.

- Core: classroom_menu_roster_import.py:323 and classroom_menu_student_edit.py:201 use legacy commits; CLI equivalents roster_imports.py:280 and roster_edits.py:353. Preserve compatibility sinks, migrate supported routes to reviewed lock-bound state checks.
- ScoreForm: class_pair_commit.py:192,242 metadata then roster; folders.py:186 missing roster; roster_workflows.py:415 replacement. workflows.py:360 assigns `roster_workflows.write_class_roster = write_class_roster` — include injected alias in tests, not merely direct imports.
- Quillan: roster_management.py:227,230 roster then metadata; :235 cleanup unlink; :375 replacement; roster_workflows.py:636 staged save. Refuse unsupported pairs before publication; never delete a competing creator's file.
- Suite: classroom_apply.py:246–276 resolves service dependencies; :744 metadata publication; :760 import committer. Test dependency capability rejection and no fallback, KEEP and partial completion.
- Meridian, Concord, Vitrine, Portia: no direct matching writer calls in examined application identity output. Do not equate this with exhaustive read-only proof. Fixture and qualification scripts have separate write authority: e.g. Vitrine scripts/validate_subject_workflows.py:274 explicitly unlinks roster; Portia scripts/smoke_test_issue53_end_to_end_wheel.py:249–250 writes rosters. These are not ordinary teacher entry points. Existing scripts are not automatically admitted under Lab custody.

## Proposed A4 witness ordering

1. Baseline established between untracked review and legacy commit; compare against post-baseline snapshot. Direct CLI and shared menu variants. Preserve baseline and show actual legacy result before changing behavior.
2. Stale metadata/incarnation and candidate, byte-only versus canonical CSV changes; no-op controls.
3. Quillan competing creation cleanup; ScoreForm pair interruption and journal divergence; Suite stale later class and KEEP; missing roster with existing history in ScoreForm setup.
4. Windows reparse simulation and non-sync native canaries; no live provider tests or blanket relaxation.

All witnesses require fresh admitted fictional clones and independent custody guards per #260; no existing seals, production paths or real profiles. Remaining A3 work: correlate generic mutation/dispatch hits, inspect full helper and maintenance bodies, reconcile packaged manifests, communicate owner dispositions. A3 remains open; no runtime claim, implementation or release authorization.
