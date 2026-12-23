# EDEN-0 / ACTIVE-1: active vs random exploration; frozen rule

Written and committed **before** any comparison result (2026-12-21). Development. The demonstration run of `demo.py`
(family 1, layouts 1 → 2) was seen while building and is NOT part of the comparison set.

**Worlds.** EDEN-0 level E2 (unknown action meanings, unknown blocking codes, a persistent switch that opens gates; codes
and actions permuted per family). Comparison set: families 11-22 (12 families); per family, exploration layout 1 and
transfer layout 2.

**Arms.** Both use the same learner (`rei/worldmodel.py`: per-component executable programs from REI's shared
synthesizers), the same goal phase (plan over the learned model, replan on surprise) and the same transfer phase; they
differ only in how exploration actions are chosen:
- **ACTIVE:** ACTIVE-1, hypothesis disagreement plus epistemic novelty, navigation to the nearest informative state,
  stopping when nothing informative is reachable;
- **RANDOM:** uniformly random actions (seed = family).

**Budget:** at most 60 exploration interactions each. ACTIVE may stop earlier; RANDOM always uses all 60. The goal and
transfer phases have at most 40 steps each.

**Measures** (evaluator side; the identification check uses environment snapshots and is never shown to REI):
- **I:** interactions until the model predicts every reachable (state, action) pair of the exploration layout exactly,
  censored at 61 when never reached;
- **F:** the identification fraction at the end of exploration;
- **G:** goal reached in the exploration layout;
- **T:** goal reached in the unseen transfer layout without further exploration (planning on the acquired model, with
  replanning on surprise), and the transfer identification fraction.

**Frozen rule.** ACTIVE is better than RANDOM if ALL of these hold:
1. median I(ACTIVE) < median I(RANDOM);
2. F(ACTIVE) ≥ F(RANDOM) in at least 8 of 12 families;
3. transfer successes T(ACTIVE) ≥ T(RANDOM), and T(ACTIVE) ≥ 9 of 12;
4. integrity: no exceptions, and deterministic (a rerun of 2 families gives identical results).

Otherwise the result is recorded as a negative.

## RULE-2 (written 2026-12-21 after the RULE-1 run began and before any fixed-code result)

During the RULE-1 run, family 12 ACTIVE stopped after 8 steps with identification 0. Diagnosis: gate rows were labeled
with the displacement hypothesis current at observation time; a wrong early displacement guess made the gate rows
contradictory, so no gate program existed and the model could neither predict nor navigate. Fix (rei/worldmodel.py):
gate rows come only from actions whose displacement was observed, and they are rebuilt from stored experience whenever
the displacement model changes. A second defect found on family 12 with the first fix: an action never observed to move
(always blocked from the corner where it was tried) kept a generalized wrong displacement, and navigation routed through
it forever. Fix: the model simulates no transition for an action whose displacement was never observed. RULE-1's result stands as recorded on the pre-fix code.

RULE-2 repeats RULE-1 unchanged (arms, budget 60, measures I/F/G/T, criteria 1-4, determinism rerun of the first 2
families) on FRESH families 23-34 at E2 with the fixed code. Families 1 and 12 were used for diagnosis and are not in
RULE-2.
