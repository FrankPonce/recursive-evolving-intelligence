# NEURO-C2 run 3: scorer v3 (DREAM-2 and TEACH training sources), frozen rule

**Status:** frozen 2026-12-21. Committed while the v3 training was running, before any v3 training, offline or Verda
result had been seen.

## The change (only this)

Scorer v3, `rei/neuro_c2_model_v3.json`, used by the extra `NC2V3` (bench arm `NEW+ALL+M2r+W2+NC2V3`). NC2 stays opt-in
(`DEFAULT_NC2 = ()`, RESULT-CONFIRM.md).

Same features (nc2-feat-v2), operators, sampling, placement ('unused') and charging as v2. Only the training data
differs: 6 on-policy iterations, seed 2 (v2's generated stream, 250 generated tasks per iteration), plus an equal share
per iteration of two new sources (`experiments/NEURO-C2/sources.py`):
- **DREAM-2:** missed-step traces from REI's own study, the exercises her ordinary solver missed or was slow on.
  - File `results/dream2/nc2_tasks.jsonl` from DREAM-2 on Verda (2d68fbc), sha256 b9d59b71…5746ab, 2,612 tasks.
  - Training part: 2,102 tasks, after a fixed sha256 split on the task id that holds out 1 in 5 (510 tasks).
- **TEACH:** the generated TEACH tasks REI solved hidden-valid (`experiments/TEACH/results/2026-12-21/solve`), each
  with the program REI found, traced into NEURO-C2 operator applications on the 8 visible cases. 433 tasks.

Neither source reads development, benchmark or sealed material.

## Offline gate (before any Verda run)

v3 goes to Verda only if both hold:
1. On the DREAM-2 held-out tasks (all 510), NEURO-C2's search alone at 1 s per task solves strictly more with v3 than
   with v2.
2. On v2's generated held-out set (80 tasks, seed 10002), v3 solves no fewer than v2 does when evaluated in the same
   run.

If the gate fails, v3 is recorded and not run.

## Run

`experiments/NEURO-C2/verda_nc2v3.sh`, launched by the main session. SMOKE=1 first.

Arms:
- `NEW+ALL+M2r+W2`: the current default;
- `NEW+ALL+M2r+W2+NC2`: NC2 with v2;
- `NEW+ALL+M2r+W2+NC2V3`: NC2 with v3.

Work 10 s on dev592, dev83 and SM55, plus wall 10 s on dev83. Fresh state, native3, seq-8192.

## Frozen rule: does v3 replace v2 as NC2's scorer?

The comparison is +NC2V3 vs +NC2. v3 replaces v2 (the `NC2` extra then loads v3) only if all of these hold:
1. hidden-valid is not lower on any work set;
2. total wrong fits over the work sets are not higher;
3. **the targeted class:** over the three work sets, the number of tasks answered by route `neuro_c2` and hidden-valid is
   strictly higher.
   - NC2 runs only on tasks the ordinary solve leaves unanswered, and under a work budget that solve is identical
     across arms. So this count is NC2's contribution, and a tie keeps v2.
4. wall 10 s dev83 hidden-valid is not lower by more than one task.
   - RESULT-CONFIRM.md showed a single-task wall difference (list_functions/c179) that came from wall-clock timing in
     the ordinary solve, which both NC2 arms share.

**No default change from this run.** Both NC2 arms are reported against the default for information only. Putting NC2
back into the default needs its own confirmation under CONFIRM.md's rule.

**Reported regardless:**
- the training log (`train_log_v3.txt`) and the offline gate numbers;
- per-task differences between the three arms;
- NC2-route answers and wrong fits per arm;
- whether run 2's three NC2 tasks recur.

## Addendum (after freezing, before any Verda result; training was in progress): report only

The owner decided on 2026-12-21 that future wall-clock gates are judged on the median of three independent wall runs per
arm. Frozen rules are not changed, so condition 4 above, on the single wall run, still decides this run. The script also
runs two more independent wall 10 s dev83 runs (`wall_dev83_r2`, `wall_dev83_r3`), and the summary reports the median of
the three per arm, labeled REPORT ONLY.
