# Core 0.6.8 corrected rehearsal · 2026-12-24

The [current register](core_development_register.md) records the subsequent ARM64 pass and owner approval. The receipts below describe the earlier rehearsal. No change to deployment permission. Earlier Surface acceptance applies only to its original wheel. The [assignment](https://github.com/Paper-Data-Suite/pds-core/issues/258#issuecomment-8020617574) and [findings](https://github.com/Paper-Data-Suite/pds-core/issues/261#issuecomment-8020609772) govern this run.

## Review inputs

| Input | Git object |
| --- | --- |
| Base | `87a30fcc0bc3498778a9e4de8fb1535e168d096b` |
| #261 writers | `7ea142dac39a68dd1a27df42eae2520627981159` |
| #257 evidence | `3b52cc73fdf031c1391d53256e92bea2f86a2327` |
| #258 packaging | `1ddacea2f6d0a632683c03abadbc1cb99108d35a` |
| Integrated Git tree | `f1e8ffadfc4c8b8eda5f275e8f642dbf567c6e29` |

The assembly uses a temporary index. Later review records and build helpers are outside the frozen tree. No merge is needed. The exported source contains the earlier assembler. Use the pinned assembler and freeze script from the audit checkout for reproduction.

Local `bfb0bd1309ff4eb07c42acbf075ce33e4b3e43a1` and `778c724f8aac95f28660faae537ff77709aea510` have the same runtime and packaging. Only the register, issue258 compatibility draft, callers and Surface scripts and installed boundary tests differed. Comparing the latter snapshot by path and blob against 8a74f87, 52a4dba and b369aa6 found [12 local-only contents and the subsequent correction diff](validation/core068-corrected/reconciliation.json). The audit branch supplies 0.6.8 declarations, release notes, changelog and release tests. Writers supplies callers and native probes. Evidence supplies installed boundaries, with shared menu coverage on writers. The assembler combines the two CLI filters and requires parser blob `4f64f992a9d618b2fc77d2f4b00d9b7d8383179f`. Neither local commit is required to rebuild.

Relative to 778c724, only the roster write lock, classroom enrollment history menu and enrollment history API changed in the runtime. Packaging declarations stayed identical. The remaining differences are tests, documentation, assembly and offline runner tooling.

## Qualification

- New regressions against the old integration yielded 12 failures and 4 passes. The corrected focused run passed 20 tests. Both public writers now reject reserved ledger paths and aliased parents before creating directories, locks or temporary files. Tests check finalized, pending, abandoned, missing and absent-ledger cases, unchanged content and membership, and unrelated writes.
- Direct baseline activation takes year then roster through readback after confirmation. The standalone menu reuses its held year lock. Tests cover a winning close, a contending close, cleanup and later close, and shared-menu refusal.
- #257 retained its scope. Its 20 focused tests passed. Integrated coverage includes default denial, active publication, schema 2 rebuild, closure-only reads, stale preview, replay denial and withdrawal. The stable mixed reader refused without damaging the catalog.
- Windows source suite passed 4,139 with 24 skips. Debian under WSL passed all 24 matched test identities (23 symlink cases and junction expiry). A real Windows junction and clock advance, synthetic recovery, interruptions and actual classroom entry points also passed. Integrated Ruff and mypy passed. Layout and released fixture checks passed 51 tests.
- Both archives matched all 115 intended runtime files. Wheel bytes were also compared against Git file contents. Strict Twine, release verifier, clean installations, pip check and installed acceptance passed. Two builds reproduced all three final hashes after normalizing archive bookkeeping. The freeze step compares the original and normalized inventory and file bytes.
- [Claw report](validation/core068-corrected/report.json) records native AMD64 CPython 3.14.1, 18/18 stages and the tested wheel. Installed tests passed 160 with zero skips. The report retains the raw sdist hash. The launcher consumes the wheel. The normalized sdist passed a separate clean installation and verification. [Final receipt](validation/core068-corrected/final.json) records both the run identity and final digests.
- Seven released controls on 0.6.7 and seven candidate comparisons met expectations. Suite 0.2.0 refused the candidate under its exact pin. ScoreForm 0.13.0 and Quillan 0.10.6 writer checks passed. Other consumers were Concord 0.3.4, Meridian 0.4.3, Vitrine 0.4.0 and Portia 0.2.0.
- Product, candidate and control environments are siblings of the payload. Mixed-reader and filesystem probes use the same Concord control. Source-shadow rejection, payload completeness, offline installs, origins, hashes and native checks remain enforced. The final ARM64 launcher refused AMD64 as expected.

## Rebuild from a clean full clone

Check out the audit revision containing this document with all three development histories fetched. Use Windows AMD64 CPython 3.14.1, build 1.5.0, setuptools 84.2.1 and Twine 7.0.0. Run at the checkout root, stopping on any nonzero exit. Only dependency acquisition needs authenticated GitHub CLI and PyPI access. Omit `--fetch` for a prefilled pinned wheelhouse.

```powershell
$run = Join-Path $env:TEMP ("core068-" + [guid]::NewGuid())
python -I scripts/assemble_v068.py $run
$env:SOURCE_DATE_EPOCH = (Get-Content "$run\source.json" -Raw | ConvertFrom-Json).epoch
python -I -m build --no-isolation --outdir "$run\raw" "$run\src"
python -I scripts/freeze_v068.py $run
python -I -m twine check --strict "$run\dist\*"
python -I "$run\src\scripts\verify_v068_release_artifacts.py" --wheel "$run\dist\pds_core-0.6.8-py3-none-any.whl" --sdist "$run\dist\pds_core-0.6.8.tar.gz"
python -I "$run\src\scripts\build_surface_v068.py" "$run\arm" "$run\Core068-Surface.pyz" --fetch
```

| Artifact | SHA-256 |
| --- | --- |
| pds_core-0.6.8-py3-none-any.whl | `b4fb914d4feb224a7f3c0a8e9f9f99a5049cd89354a4c0560a7a29a48f78549e` |
| pds_core-0.6.8.tar.gz | `f1eec2470eddb79b2ac659d43c667ad11fd881a5805bd4955bc8880852585895` |
| Core068-Surface.pyz | `0874753212e4e4c7714c18dc6eb2d69b77ab49c4c08c5d148e213d04413ed12e` |

## Surface handoff

Copy only the frozen pyz to an unsynced local Surface folder. Run this single block there with standard GIL CPython 3.14 ARM64. Keep the entire unique results directory printed by the launcher, including report.json, summary.txt and any failed stage log. Do not reuse the earlier transcript as acceptance.

```powershell
$ErrorActionPreference = 'Stop'
$bundle = (Resolve-Path -LiteralPath '.\Core068-Surface.pyz').Path
$python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python314-ARM64\python.exe'
if ((Get-FileHash -LiteralPath $bundle -Algorithm SHA256).Hash -ne '0874753212e4e4c7714c18dc6eb2d69b77ab49c4c08c5d148e213d04413ed12e') { throw 'Surface bundle hash mismatch' }
& $python -I $bundle
if ($LASTEXITCODE -ne 0) { throw 'Qualification failed. Retain the printed results folder.' }
```
