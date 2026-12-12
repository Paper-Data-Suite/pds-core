# Issue #256 D1 integrity qualification

Development-qualified baseline: be1a8b479a7534fed18e63a206357759fe8dd6e6
(tree 1922e0bea57271759af24d5e51e03556e361b397).
Reported Windows AMD64 Python 3.14.1: 23 targeted passed / 1 skipped;
3913 full passed / 24 skipped. Archive not independently verified.

D1 adds synthetic adversarial tests for preflight read bounds, before/after
roster replacement failures, finalized pending cleanup, reviewed rebaseline
archive/publication/cleanup failure, legacy pair ordering (synthetic equivalent
Core operations, not actual downstream modules), same-year incarnation change,
last-student refusal, generic writer isolation, fork/corruption, read-only
conflict behavior, actual subprocess death after roster replacement, and
native redirected directory rejection (Windows junction / POSIX symlink).
The subprocess test owns its disposable workspace and joins the dead child
before manually clearing its stale lock. Production never auto-breaks locks.

Correct a concrete candidate read-back defect: enforce the existing history
observation byte bound and CSV parser field limits before preparation; reject
nonregular metadata paths before reading. No changes to legacy roster APIs.
Qualification uses the full source regression and explicit skipped-test reasons.
Test authoring is not a passing test result.

Remaining limitations: no guarantee against unobservable external writes,
ABA, rollback, mixed-version pair operations, or distributed concurrency.
Same-scope recovery only; corrupt or changed-scope ledgers remain preserved for
offline inspection. D2 installed x64/ARM64 and D3 actual consumer/backup
qualification are separate gates; synthetic equivalent operations are not a
substitute for actual module acceptance.
