# Erratum (P0 combined screen): the smoke run's rows were counted with the full run's

Found 2026-12-22, from the saved rows, while checking which past runs one-Rei-per-arm could affect
(`ARM_ISOLATION.md`). `P0_RESULT.md` is left as written; this file corrects its counts.

**Both verdicts stand:** the integrated single-shot profile is kept, and COND, COVER and MULTIHYP stay off.

## What happened

- `bench_mode.py` appends its rows, and its summary counts every row in the output folder.
- `verda_p0_screen.sh` writes the smoke run (`SMOKE=1`: 1 s budget, first 6 tasks of each set) and the full run into
  the same folder, `results/p0`. The run did both, 12:17:54Z and 12:20:12Z.
- So 6 tasks of every set were counted twice in every arm: once at 1 s and once at 10 s. This is why the sets appear as
  598, 83 and 61 tasks; they have 592, 77 and 55.
- The full run's own rows are complete and unaffected: it ran in new processes, and only the count was wrong.

## Recount

`append_recount.py` separates the two runs (the smoke rows come first in each worker's file; what remains is every
arm x task exactly once) and counts the full run with the runner's own summary function. Counts:
`results/append_recount.json`. No task was rerun.

Single shot, v7 10 s, hidden-valid / wrong fits, recorded -> corrected:

| set (recorded -> corrected tasks) | NEW+ALL | profile | profile + COND + MULTIHYP | profile + COVER + MULTIHYP |
|---|---|---|---|---|
| integer dev (598 -> 592) | 170 / 2 -> 164 / 2 | 181 / 2 -> 175 / 2 | 178 / 2 -> 172 / 2 | 181 / 5 -> 175 / 5 |
| EXT-3 dev (83 -> 77) | 21 / 12 -> 20 / 9 | 21 / 13 -> 20 / 10 | 21 / 13 -> 20 / 10 | 21 / 14 -> 20 / 11 |
| SM dev (61 -> 55) | 7 / 0 -> 6 / 0 | 14 / 0 -> 12 / 0 | 28 / 1 -> 25 / 1 | 29 / 0 -> 27 / 0 |
| **combined (742 -> 724)** | 198 / 14 -> **190 / 11** | 216 / 15 -> **207 / 12** | 227 / 16 -> **217 / 13** | 231 / 19 -> **222 / 16** |

Wall 10 s on the EXT-3 dev set (83 -> 77 tasks):

| arm | recorded | corrected |
|---|---|---|
| profile | 30 / 14 | 29 / 11 |
| profile + COND + MULTIHYP | 32 / 12 | 31 / 9 |
| profile + COVER + MULTIHYP | 31 / 14 | 30 / 11 |

Five of the 77 EXT-3 dev tasks have no hidden cases, so at most 72 can count as hidden-valid. They are the same 72 on
which the language-model pilot was scored.

Every arm still has 0 errors and 0 kernel/compiled disagreements.

An independent check: COVER-4's baseline is the same profile on the same 724 tasks, run later in a clean folder, and it
scored 207 / 12 (`experiments/COVER-4/RESULT.md`).

## The frozen rule on the corrected counts

`p0_summary.py`, unchanged, was run on a temporary copy that holds only the full run's rows.

| condition | recorded | corrected | holds |
|---|---|---|---|
| profile: hidden-valid >= NEW+ALL's | 216 >= 198 | 207 >= 190 | yes |
| profile: wrong fits <= NEW+ALL's + 2 | 15 <= 16 | 12 <= 13 | yes |
| COND + MULTIHYP: more hidden-valid than the profile | 227 > 216 | 217 > 207 | yes |
| COND + MULTIHYP: wrong fits <= the profile's | 16 <= 15 | 13 <= 12 | **no** |
| COVER + MULTIHYP: more hidden-valid than the profile | 231 > 216 | 222 > 207 | yes |
| COVER + MULTIHYP: wrong fits <= the profile's | 19 <= 15 | 16 <= 12 | **no** |

- **Profile: KEEP stands.** The gain is +17 solves, not +18; the wrong fits stay at +1.
- **Extras: OFF stands.** Both still fail on wrong fits, by the same margins (+1 and +4).

## Readings in P0_RESULT.md

- "The conditional extras double state-machine solves (14 to 28/29)" holds: 12 to 25/27.
- "Under the wall budget, profile + COND + MULTIHYP is the best arm, with fewer wrong fits" holds: 31 / 9 against 29 / 11.
- "COND + MULTIHYP is -3 on integer dev; COVER + MULTIHYP is level but +3 wrong fits" holds unchanged.

## So that it does not happen again

`bench_mode.py` now refuses an output folder that already holds rows and changes nothing in it
(`tests/test_arm_isolation.py`). The same mistake affected one other run: see `BENCH_ERRATUM.md`.
