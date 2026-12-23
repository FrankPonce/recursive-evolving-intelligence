# NEURO-C2 run 4 (PREREG4): v2, v3 and the current default on the same base: result

**Verdict:** ADOPT NC2 v2 INTO THE DEFAULT. Both NC2 arms passed every condition; v2 wins on total work hidden-valid
(243 vs 242).

**Run:**
- commit 42faccd (archive: claude/neuro-c2 with main 9a21cca merged);
- launched by the main session on Verda, AMD EPYC 9655 (Turin) 16V, 8 workers, Python 3.12.3, 22.5 min;
- SMOKE=1 first;
- unit gates OK, including test_scheduler.

Results: `results/nc2-prereg4/` (`summary.json`) and `results/nc2-prereg4-smoke/`.

On this layout the portfolio was off in every run (PREREG4 base note).

| set | default | +NC2 (v2) | +NC2V3 (v3) |
|---|---|---|---|
| work 10 s dev592 | 181 / 2 | **182** / 2 | 181 / 2 |
| work 10 s dev83 | 24 / 6 | **25** / 6 | **25** / 6 |
| work 10 s SM55 | 36 / 1 | 36 / 1 | 36 / 1 |
| work total (hidden-valid / wrong) | 241 / 9 | **243** / 9 | 242 / 9 |
| wall 10 s dev83, runs 1–3 | 30, 30, 30 (median 30) | 31, 31, 31 (median 31) | 31, 31, 31 (median 31) |

Cells are hidden-valid / wrong fits.

## Rule (frozen)

| arm | 1. not lower on any work set | 2. higher in total | 3. wrong fits not higher | 4. median wall not lower |
|---|---|---|---|---|
| +NC2 (v2) | holds | holds | holds | holds |
| +NC2V3 (v3) | holds | holds | holds | holds |

Both pass. v2 has more total work hidden-valid, so **v2 is adopted**.

## Per task

**Work.** Every difference is an NC2 answer, all hidden-valid, no NC2 wrong fits:
- S0B:S0-B-C-06: v2 solved it via `neuro_c2`; v3 did not.
- list_functions/c174: both v2 and v3 solved it via `neuro_c2`.

**Run 2's third task, S0B:S0-B-L2-02, did not recur.** NC2 v2 ran on it (pool 400, 660 proposals, allowance not
exhausted) and found nothing. NEURO-C2 samples tuples with `random.Random(STATS['stage_runs'])`, a seed that counts the
stage runs earlier in the same worker process. So which sampled tuples a task gets depends on the task order and on the
other mechanisms in the base: it is reproducible for a fixed order, but not invariant to it. A per-task seed, for
example from the task's visible cases, would make NC2's answers independent of order. That is a possible follow-up,
not done here.

**Wall: the +1 is not NC2's.** In all three runs, both NC2 arms solved list_functions/c179 via **compose1**, the
ordinary solve, and the default arm did not.
- NC2 runs only after the ordinary solve returns nothing, so it cannot have produced or enabled a compose1 answer.
- The difference is consistent across runs and identical for v2 and v3, so it is a property of the arm, not of the
  scorer. The most likely cause is the arm's position in the worker process: the default runs first, and earlier
  records note a first-arm difference.
- In RESULT-CONFIRM.md this same task went the other way (the default solved it, the NC2 arm did not).

The wall condition held, on a difference unrelated to NC2. Measured on wall time, NC2 neither gained nor lost a task.

## v3

v3 also passes, but adds less: 1 NC2 answer against v2's 2. That matches RESULT3: v3 does better on REI's own missed
DREAM-2 exercises, but that did not show on dev. v3 stays available as the opt-in extra `NC2V3`.
