# DREAM-2 iteration 2: RESULT (2026-12-21). D2b and D2a NOT met; nothing ships; v1 stays

**Run.** `verda_dream2.sh` at c4d1eb7 (CPU-TURIN.32V.128G, 16 workers): a smoke, then the full run, 37 min in total.
- Every exercise was attempted inside its box.
- The verdict, recomputed locally with `verdict2.py`, equals the run's `verdict2.json`.
- Frozen rule: `PREREG2.md` (3cdcd9b). This was the last iteration under that rule: DREAM-2 stays off.

## Study

| level | exercises | fast | slow | failed | MH2 alternatives kept |
|---|---|---|---|---|---|
| L1 | 621 | 103 | 153 | 365 | 40 |
| L2 | 2,363 (all distinct behaviors found) | 41 | 257 | 2,065 | 44 |
| L3 | 3,000 | 197 | 571 | 2,232 | 188 |

- **Distillation:** 7,237 items (1,322 reconstructions, 5,643 missed generating programs, 272 alternatives) ->
  teach_store_v2 = 64 v1 entries + 32 new (6,072 memories).
- **NEURO-C2 traces:** `nc2_tasks.jsonl` (sha256 in `results/iter2/sha256-not-committed.txt`); const-compose trains
  NC2 v3 on these traces.

## Evaluation (hidden-valid / wrong fits)

| set | BASE | D2b / D2a |
|---|---|---|
| single-shot work 10 s dev592 | 181 / 2 | **185 / 2** |
| single-shot work 10 s dev83 | 24 / 6 | 24 / 6 |
| single-shot work 10 s SM55 | 36 / 1 | 36 / 1 |
| single-shot wall 10 s dev83 | 30 / 11 | **29 / 12** |
| lifelong (D2b: default + fallback) S0 / S1 / S2 / S3 | 38 / 27 / 34 / 35 | 38 / 27 / 34 / 36 |
| lifelong total | 134 / 8 | 135 / 8 |
| total | 405 | 409 |

- **D2b:**
  - (a) fails: wall dev83 is lower (30 -> 29);
  - (b) holds: 409 > 405;
  - (c) fails: single-shot wrong fits rose 20 -> 21.
- **D2a** fails for the same reasons: the wall set is lower, and wrong fits rose.
- **Not met. Nothing ships.**

## Is the wall dev83 loss caused by v2? (from rows)

- The one set that dropped has one changed outcome: **c130**. That task also accounts for the extra wrong fit.
  - BASE (wall) found the correct `take(tail(x), head(x))` by compose1 at 5.66 s.
  - D2 (wall) found a different program by compose1 at 5.99 s; it fits the visible cases but is hidden-invalid.
  - Both solves end far from the 10 s limit; neither is a late solve.
- **v2's gate offered no entry on c130**, in either the wall run or the work run (from the per-worker gate counters).
  - With nothing offered, D2's search on c130 is the same code path as BASE's: v1's entries are a subset of v2's, so v1
    offered nothing either.
  - The only v2-attributable difference is the gate checking 32 more entries: uncharged wall time of tens of
    milliseconds.
- **Under deterministic work accounting both arms leave c130 unsolved** (work dev83: 24 = 24, task-identical).
- **Reading:** the wall loss and the extra wrong fit are wall-clock variance. Compose1's real-time slices landed on a
  different first-fitting program. They are not an effect of what v2 offers.
- Elsewhere, v2 changed three wall dev83 solves with the same verdicts (c034, c082, c146; two of them call v2 entries).

## Was the lifelong fallback exact? (from rows)

**Not fully.**
- The fallback ran 311 times over the 8 streams and found a program 0 times. Lifelong still moved, by 3 gains and
  2 losses (S0B L1-01 and L1-06, BASE's near-limit solves at 977 G and 993 G, lost again).
- 25 of BASE's 142 found solves were charged differently.
- In 4 streams (S0A, S1A, S2A, S3B), every BASE-found solve is reproduced exactly. In the other 4 (S0B, S1B, S2B, S3A),
  the first divergence of a BASE-found solve comes after the first fallback run.

A failed fallback solve still leaves state behind:
- the new entries it offered stay in REI's library, which changes later consolidation;
- the second solve updates the engine's backward-witness statistics (the SEL-1 ordering prior). Lifelong solves run
  outside `exam()`, so nothing restores them.

The local exactness check (3 SM streams of 6 tasks, no entry offered in a fallback) was too short to show this.

**A fix, for a future preregistration (not done here):** run the fallback solve with the witness statistics restored
afterwards, and keep the offered entries only when the fallback returns a program.

## What stands

- **The pipeline:** skills, progressive exercises, time-boxed study, MH2 harvesting, NEURO-C2 traces, v2 distillation,
  and the RESUME-capable Verda script. Each run took under 40 min.
- **The NEURO-C2 traces** of both iterations, used for NC2 v3.
- **Measured, not shipped:** in both iterations v2's single-shot work-budget gain on dev592 (+6, then +4), with no
  work-budget set lower.
