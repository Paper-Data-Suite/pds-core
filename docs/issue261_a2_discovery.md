# Core #261 — A2 discovery gate

2026-12-20. Reconciled all eight commit/root-tree pairs in [A1](issue261_writer_adoption.md) against GitHub Git commit metadata. All matched; recursive tree listings reported `truncated: false`.

| Repository | Tracked blobs matching py/ps1/sh/toml/bat/cmd/rs/js/ts |
|---|---:|
| Core | 330 |
| ScoreForm | 361 |
| Quillan | 455 |
| Suite | 549 |
| Meridian | 1048 |
| Concord | 742 |
| Vitrine | 448 |
| Portia | 720 |
| Total | 4653 |

Counts include tests and scripts and are not a claim of writer coverage. A2 local source-only controller `Core261-A2-SourceAudit.py`, SHA-256 `254c20e6377a828d028f225cda4958ad9447c864113947c15367bcbb134167da`, supplied to operator separately. It fetches exact commits into temporary bare Git repositories, verifies commit/tree identity, inventories all tracked entries and runs three broad Git grep passes over tracked text (identity, mutation, dispatch). No checkout, application import, package installation, candidate execution or workspace/profile discovery. Uses authenticated GitHub CLI credential helper; explicit non-sync output root; temporary repositories cleaned on exit. One ZIP contains inventories, line hits and receipt. Controller syntax and grep patterns checked against a fictional miniature repository; full remote fetch and native run not yet observed. The controller is not a Lab fixture or admission mechanism.

On receipt: validate all eight pins, controller digest, inventory and hit digests; reconcile A1 against candidate paths, aliases, CLI registration, fallback and recovery; classify tests separately from reachable product code. Grep is discovery, not proof of absence; follow dynamic dispatch and unresolved generic writes manually. Compare packaged manifest separately. Record owner dispositions and failing-before cases before declaring Slice A complete. No production access, hosted CI, release or implementation authorization.
