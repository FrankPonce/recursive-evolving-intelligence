# P4 TEACH: RESULT (2026-12-21). The frozen rule is MET in both profiles; TAUGHT ships

**Run.** `experiments/TEACH/verda_teach.sh`, frozen rule from `PREREG.md` (4f06a27; budgets amended to 10/60/180 before
any number, f1b2768).
- **The original full run** (dda542e, CPU-TURIN.32V.128G, 16 workers, from 04:09Z) was cut short: the launcher deadline
  stopped it during step 4 (self-solving). It had saved 1,395 of the 1,480 generated tasks' solve rows
  (`results/2026-12-21/run-original-cut-short.log`).
- **The evaluation** came from the eval-only resume (`RESUME=1`, 27fac31: main bac4afe merged): smoke first, then the
  full run. It distilled the 1,395 saved rows (bad_rows 0: no row was cut mid-write) and evaluated on the then-current
  single-shot default (D_COVER4 + MH2V).
- The numbers below were recomputed locally from the fetched per-arm summaries with `verdict.py`, and they match the run's
  `verdict.json`.

## Material and the store

| item | value |
|---|---|
| generated teaching tasks | 2,166 from 55 families; **686 excluded** because their function reproduces all visible outputs of some dev592 / dev83 / SM55 task (724 evaluation tasks, visible cases only). 1,480 kept, 42 families |
| self-solving (single-shot REI, work budgets 10 / 60 / 180 s; cut short) | 1,395 rows: 736 visible fits (533 at 10 s, 179 at 60 s, 24 at 180 s); **558 valid on the generated hidden cases** (kept) |
| DREAM-1 batch (REI's living lineage, seed 0, 2000 dreams, depth 3) | 442 programs kept; **31 excluded** because they reproduce an evaluation task's visible outputs |
| distillation | 1,000 items -> 621 behaviors (rejected: 15 constant, 13 identity) -> **64 taught entries** + 621 memories |
| store | `rei/knowledge/teach_store_v1.json`, sha256 `2db32f83...e017`, schema teach-store-v1, version teach-v1, profile autonomous |

**Where the lineage learned.** The lineage (REI's own programs) learned from the development families G0, J0-J2 and
K0-K2 (`lineage/rei/history.jsonl`). These are separate from dev592's S0-S3 sessions and from dev83.

## Single-shot, work 10 s (hidden-valid / wrong fits)

| set | BASE (default) | TAUGHT | TAUGHT+M (descriptive) |
|---|---|---|---|
| dev592 (592) | 175 / 2 | **181 / 2** | 171 / 2 |
| dev83 (77) | 24 / 6 | 24 / 6 | 23 / 6 |
| SM55 (55) | 36 / 1 | 36 / 1 | 36 / 1 |
| **total** | **235 / 9** | **241 / 9** | 230 / 9 |

- **Rule:** (a) not lower on any set: yes. (b) higher in total: 241 > 235. (c) wrong fits not higher: 9 = 9. (d) unit
  gate: 25 OK. **MET: TAUGHT ships in single-shot.** TAUGHT+M was not tested under the rule, because TAUGHT passed
  first; it is reported only as a description.
- **Per task:** dev592 gained 7 tasks and lost 1 (S1A:S1-A-L1-12). The 7 gains are in S3A, S3B and S1B, and every one of
  their programs calls a taught entry, for example:
  - `d_l146380aa` = numeric sort of the unique values of x mod 10 (from the DREAM-1 lineage source);
  - `d_l9cee8f2a` = doubling every element.

  dev83 and SM55 are unchanged task by task.
- **Gate:** it offered at least one taught entry on 122 of 592 dev592 solves, 13 of 77 dev83 solves and 1 of 55 SM55
  solves; every other solve ran REI's unchanged path. Charged units rose by 0.1 % to 1.6 % per set (the gate's
  executions).

## Lifelong, work 10 s, 8 dev592 session streams (hidden-valid / wrong fits)

| group | BASE | TAUGHT |
|---|---|---|
| S0 | 38 / 3 | 38 / 3 |
| S1 | 27 / 2 | 27 / 2 |
| S2 | 34 / 2 | 34 / 2 |
| S3 | 31 / 1 | **35 / 1** |
| **total** | **130 / 8** | **134 / 8** |

- **Rule:** (a') not lower in any group: yes. (b') higher in total: 134 > 130. (c') wrong fits not higher: 8 = 8. (d')
  unit gate OK. **MET: TAUGHT ships in lifelong.**
- **Per task:** 8 gains, all in S3, and 4 losses, all control tasks (S3A C-03 and C-08, S3B C-03 and C-06).

## Readings and caveats

- **Where the gain comes from.** It comes from gated, bounded taught entries, and it is concentrated in the S3 family
  group. Its largest single source is an entry distilled from REI's own lineage programs (DREAM-1). That source learned on
  separate development families.
  - The exclusion filter guarantees that no taught program reproduces an evaluation task's visible outputs.
  - Pieces of programs (subtrees) are shared knowledge by design.
  - Concept overlap between the J/K development families and S3 is possible.
- **Interference is not gone.** The 4 lifelong losses are all end-of-stream controls (the pattern CONST-1 Stage B
  showed). They were within the rule here, but worth watching as the store grows.
- **TAUGHT+M (taught memories in semantic memory) is worse** than BASE (230 vs 235). Memories should not be loaded
  unbounded; this matches the earlier pre-learned-library finding.
- **Cut-short self-solving:** 85 generated tasks were never attempted. The store was distilled from 1,395 rows, and the
  rule was applied unchanged.
- dev83, the set compared with Qwen3.5-2B, did not move (24). The gain is on REI's integer development material.

## Files

`results/2026-12-21/`:
- `verdict.json`; `run.log` (resume run); `run-original-cut-short.log`; `env.txt`; `data_sha256.txt`; `unit.log`;
  `tasks.jsonl.report.json`;
- `solve/rows-w*.jsonl` (generated tasks only);
- `ss_*/` and `ll_*/` (summary, config, rows);
- `sha256-not-committed.txt`: the sha256 of tasks.jsonl, the store and the DREAM-1 batch. These are regenerable
  deterministically, and the store is committed at `rei/knowledge/`.

The full fetched outputs are kept at `D:\Repos\rei-build\tea3\out\results\teach`, and the original run's at `...\tea2\...`.
