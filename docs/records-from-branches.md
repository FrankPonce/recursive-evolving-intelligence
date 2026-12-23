# Records brought to main from unmerged branches (2026-12-22)

The full audit (D17) found results whose rules and records existed only on branches. Their record files are now on main:
plans, results, notes, summaries and run logs. **What was not brought:** code, raw rows, build and unit-test logs, smoke
folders, models, and files over 100 KB. The one exception is the verifier's trainer and generator (D18).

**Keep these branches, or tag them, before any cleanup.** They still hold the code each result was measured with, and the
raw rows that are in git. "Left" counts the branch's other new or
changed files, code included, that were not brought.

| branch | tip | date | files brought | left | where they went |
|---|---|---|---|---|---|
| `claude/c2dev-fix` | `a2937e0` | 2026-12-20 | 1 | 0 | `experiments/C2-DEV` |
| `claude/ctx2-track-r` | `ff593e2` | 2026-12-20 | 5 | 12 | `experiments/CTX-2` |
| `claude/dream2` | `30a7694` | 2026-12-21 | 47 | 236 | `experiments/DREAM-2` |
| `claude/ext3-integration` | `88bbd8c` | 2026-12-20 | 27 | 13 | `experiments/CAP-1`, `experiments/CURRICULUM-1`, `experiments/NATIVE-3` |
| `claude/libbound-v2` | `036c7e1` | 2026-12-21 | 9 | 1 | `experiments/LIB-1` |
| `claude/meta1-reflex` | `05ea7f2` | 2026-12-21 | 19 | 10 | `experiments/META-1` |
| `claude/mh2v1` | `6d1f150` | 2026-12-21 | 12 | 139 | `experiments/MH2V1` |
| `claude/multihyp2` | `884abf6` | 2026-12-21 | 21 | 238 | `experiments/MULTIHYP-2` |
| `claude/native-factorial-fd3a1f` | `ba7baea` | 2026-12-20 | 29 | 15 | `experiments/CAP-1`, `experiments/CURRICULUM-1`, `experiments/NATIVE-3` |
| `claude/neuro-a-957a0b` | `d903011` | 2026-12-21 | 28 | 268 | `experiments/NEURO-A` |
| `claude/neuro-c2` | `4b44f05` | 2026-12-21 | 17 | 143 | `experiments/NEURO-C2` |
| `claude/neurob-fast` | `614d940` | 2026-12-21 | 11 | 25 | `experiments/GUIDE-1` |
| `claude/parallel-b` | `ea3c5a0` | 2026-12-21 | 19 | 387 | `experiments/PARALLEL-B` |
| `claude/typed-synth` | `ba6bf74` | 2026-12-21 | 21 | 260 | `docs/research`, `experiments/TYPED-SYNTH` |
| `claude/verifier-p3` | `44a7d8d` | 2026-12-21 | 32 | 389 | `experiments/VERIFIER` |
| `claude/vocab-p6` | `105c4f3` | 2026-12-21 | 18 | 4 | `experiments/VOCAB-P6` |
| `claude/vocab-p7` | `f0b05de` | 2026-12-21 | 21 | 9 | `experiments/VOCAB-P6`, `experiments/VOCAB-P7` |
| `claude/vocab-p7-lb` | `43cf243` | 2026-12-21 | 35 | 13 | `experiments/VOCAB-P6`, `experiments/VOCAB-P7` |

A file found on several branches is counted under each, so the column adds up to more than the 323 files brought.
Unmerged branches with nothing to bring: `claude/enum-opcost`, `claude/lib-bound`, `claude/pool-startup`.

**Files that differed between places:**
- `experiments/CURRICULUM-1/PREREG-PHASE2.md` is the frozen version, from `claude/native-factorial-fd3a1f`.
- `experiments/GUIDE-1/STATUS.md` is the newest version, from `claude/neurob-fast`.
- `experiments/NEURO-C2/PREREG3.md` and `experiments/NATIVE-3/NOTES.md` were already on main; only text added at the end
  on a branch was added.
