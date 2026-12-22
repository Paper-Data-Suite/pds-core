# Core #261 A4-R1 Claw source regression

[Approval](https://github.com/Paper-Data-Suite/pds-synthetic-lab/issues/1#issuecomment-7900437158) · [Original witness](https://github.com/Paper-Data-Suite/pds-core/blob/c064183064295770b55fa6af63627a3cd8d1e46f/tests/witness_issue261_import_boundary.py#L143)

The operator transcript reports native win-amd64 batch `core261-a4-batch-5e6130d118b6a53b` FAILED, exit 1. Receipt SHA-256 `3aa301ee140eff441ca37ac6617df975a44bc7e3baf4c084f28db4d88c8fc3e4`. Lab b7da465eb34090577c3fcbb834d448806b1d1009, Core c064183064295770b55fa6af63627a3cd8d1e46f. The launcher matched the approved measurement before execution. Raw receipts remain on the Claw. Independent receipt verification is pending.

| Case | Run suffix after core261-a4- | Outcome | Receipt SHA-256 |
| --- | --- | --- | --- |
| control-cli-import | 3c61b147a04a14e6 | PASS | d2db69c1c0ad03de0e76a6a10d3b22f43af2ccc2a7b1128df237c756e07469e2 |
| control-cli-remove | 129d2de7a43c7583 | PASS | 2fd248a5e68a22bf653c86425f8eb03e65d8d8d3b8ab2c705142a2b57f900465 |
| control-menu-import | d85ae572d0154058 | PASS | e8e7c639b064b6c5924a5377eab519913dce78893ac493533ae2c0863e6e0ae3 |
| control-menu-remove | 523bf59fb3372bc2 | PASS | 27e8625f4060aa1a325c2d2a689fc9bf9261e407a40fea47f81ddcfef9cd83bb |
| baseline-cli-import | cbc8cad7f4853e89 | STALE_WRITE_FAILED | 070f1b4f1222c72d7f17a00fa26792b1666c0612d2c2bb74ccf2e276207b0f40 |
| baseline-cli-remove | 4bc71d38fa118cbb | STALE_WRITE_FAILED | f109045340c6fd7a559c0f0049483fe136a4aeac29b464283587b119eb6d6f03 |
| baseline-menu-import | fa80e11db4645868 | STALE_WRITE_FAILED | bc045fa800ab3fa3000c15c248ac46e543f75bd1f245b694592926e1848dae87 |
| baseline-menu-remove | 0c822c88ab658219 | STALE_WRITE_FAILED | 882bdcc31e287258f60473cb9513ccf88bea3b4d7cae56d9c987ca5c0f344872 |

## Interpretation and bounded correction

All four controls removed the selected learner while history stayed unestablished. In every intervention, baseline establishment completed after review and before roster lock acquisition. The old commit reported success, only the roster changed, the ledger remained byte-identical and both membership queries reported conflict. Preserve these failures. Never replay the batch.

The import and student edit services now accept an opt-in requirement for absent history. The two CLI commit commands and both untracked classroom paths request it. A participating writer checks under the existing roster lock before mutation. Any history entry or inspection failure blocks that path. A CLI caller with established history must use the history-aware classroom workflow. The classroom retains its separate reviewed history-aware path. Existing direct service callers retain their prior default.

This addresses the reproduced baseline race only. Full scope and raw byte binding, absent-after-deletion detection, unrelated writers, pair operations and installed qualification remain open. A new Lab decision is required for a fresh batch. Keep the original witness unchanged and require four normal successes plus four safe refusals with unchanged post-baseline files and coherent membership.
