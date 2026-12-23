# Erratum (EXT-3 benchmark mode, run `ext3bench`): the smoke run's rows were counted with the full run's

Found 2026-12-22, from the saved rows, together with the P0 case (`P0_ERRATUM.md`: same cause, same method). This run has
no RESULT file; its record is `docs/status/2026-12-20-day.md`, section 4.2, which is left as written.

**The readings stand:** the same arms pass the proposed adoption rule, and the pre-learned library still hurts.

## What happened

`verda_bench.sh` ran its smoke run (07:10:35Z, first 6 tasks of each set, the same 10 s and 30 s budgets) and its full
run (07:16:01Z) into the same folder. `bench_mode.py` appends rows and counts every row in the folder, so 6 tasks of
every set were counted twice in every arm. The sets have 592 and 77 tasks, not 598 and 83. The full run's own rows are
complete and unaffected.

Counts: `append_recount.py`, `results/append_recount.json`. No task was rerun.

## Static screen, v7 work 10 s (hidden-valid / wrong fits, recorded -> corrected)

| arm | dev592 | dev77 | combined 669 |
|---|---|---|---|
| B0 | 119 / 8 -> 114 / 7 | 21 / 11 -> 20 / 8 | 140 / 19 -> 134 / 15 |
| NEW | 131 / 8 -> 126 / 7 | 20 / 10 -> 19 / 7 | 151 / 18 -> **145 / 14** |
| NEW + I1 | 139 / 8 -> 134 / 7 | 20 / 10 -> 19 / 7 | 159 / 18 -> 153 / 14 |
| NEW + P-1b | 152 / 8 -> 147 / 7 | 21 / 12 -> 20 / 9 | 173 / 20 -> 167 / 16 |
| NEW + K-SABC | 144 / 2 -> 138 / 2 | 20 / 10 -> 19 / 7 | 164 / 12 -> 157 / 9 |
| NEW + K-SABC + P-1b | 166 / 2 -> 160 / 2 | 21 / 12 -> 20 / 9 | 187 / 14 -> **180 / 11** |
| NEW + ALL | 169 / 2 -> 163 / 2 | 21 / 12 -> 20 / 9 | 190 / 14 -> **183 / 11** |

The status note already gave 669 (592 + 77) as the combined number of tasks, but its counts came from 681 rows per arm.
Wins and losses against NEW were counted by task and do not change. NEW + ALL's 9 kernel/compiled disagreements on
dev592 are all in the full run's rows and do not change; there are no errors.

## The proposed adoption rule on the corrected counts

The rule is hidden-valid >= NEW's + 3 on the 669 tasks, wrong fits <= NEW's, and losses <= wins / 3. It was a proposal
in the status note, not a frozen rule.

| arm | hidden-valid (>= 148) | wrong fits (<= 14) | wins / losses | passes, recorded | passes, corrected |
|---|---|---|---|---|---|
| B0 | 134 | 15 | 3 / 14 | no | no |
| NEW + I1 | 153 | 14 | 8 / 0 | yes | yes |
| NEW + P-1b | 167 | 16 | 25 / 3 | no (wrong fits) | no (wrong fits) |
| NEW + K-SABC | 157 | 9 | 12 / 0 | yes | yes |
| NEW + K-SABC + P-1b | 180 | 11 | 37 / 2 | yes | yes |
| **NEW + ALL** | 183 | 11 | 40 / 2 | yes | yes |

NEW + ALL's gain over NEW is +38, not +39. It remains the best arm.

## Real-time budget and pre-learned library (EXT-3 dev, 83 -> 77 tasks)

| run | recorded | corrected |
|---|---|---|
| wall 10 s, NEW | 24 / 11 | 23 / 7 |
| wall 10 s, NEW + ALL | 31 / 14 (+8, -1) | 30 / 10 (+8, -1) |
| wall 30 s, NEW | 23 / 13 | 22 / 9 |
| wall 30 s, NEW + ALL | 30 / 16 | 29 / 12 |
| work 10 s, NEW with the library | 12 / 7 | 11 / 4 |
| work 10 s, NEW with the library, relevance top 8 | 21 / 10 | 20 / 7 |
| wall 30 s, NEW with the library | 17 / 14 | 16 / 11 |

- **The library hurts, as recorded:** 11 against 19 without it at work 10 s, and 16 against 22 at wall 30 s. With the
  top-8 filter it is about neutral (20 against 19).
- **The observation next to Qwen3.5-2B:** NEW + ALL at wall 10 s solves 30, not 31. Five of the 77 tasks have no hidden
  cases, so REI is scored on 72 tasks, and they are the same 72 as the model's 21 of 72. The comparison is still not
  matched in information or compute.
