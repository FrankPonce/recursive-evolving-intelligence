# NEURO-A screen run 2 (the one more iteration): preregistration, frozen 2026-12-21 before any run-2 result

Context: run 1 (RESULT1.md) gave NA 217 / 13 vs B 207 / 12 at work 10 s: KEEP OFF by one wrong fit, and worse at
wall 10 s on dev83 (28 vs 30). Its causes:
- **Wall:** bidir was forced onto the Python reference, because rei_native.Enumerator took no operator costs.
- **Wrong fits:** the new wrong fits were bidir first fits of shallow overfit programs.
- **Losses:** one displacement and one truncation at a stage's level cap.

## Changes (NEUROA = run 2; NEUROA_R1 = run 1 exactly, as a reference arm)
Model and data are unchanged: `neuroa-ea170756baf9`, ds1.
1. **Native bidir with costs.** When `rei_native.Enumerator` takes `op_cost` (branch claude/enum-opcost; marked
   `NativeEnumerator.OP_COST = True`), bidir stays native and gets the same cost tiers. The Python-bidir patch is gone
   for run 2. The Verda script refuses to run if the native enumerator does not advertise op_cost.
2. **Completion pass (option a).** A stage that finishes its levels (max_level) while operators are still delayed
   restores its own costs and continues from level 1 with the budget it has left. Nothing the unguided stage would
   reach becomes unreachable, and the pass never displaces the guided search, because it only runs when the stage
   would otherwise stop.
   - Applies to Python enumerators and the native bidir enumerator.
   - Native REI-best searches fix their costs at start, so they are not covered (documented limitation).
3. **Bidir guard (option c).** A bidir first fit whose ranked spine operators ALL have probability below 0.05 is not
   accepted; bidir keeps searching.
   - If nothing else fits by the end of the solve, the deferred fit is returned. A 2 % allowance reserve protects it,
     as MULTIHYP protects its incumbent. So the guard can replace a fit, but never turns a solve into an abstention.
   - Threshold 0.05: calibrated on P3's generated tasks only. Below 0.05, generated bidir incumbents were 2 wrong /
     0 correct; for comparison, compose1 incumbents were 150 / 21.
4. **guide_infer (work accounting).** Each ranked task is charged
   `count = model multiply-adds + 8 x feature element visits`, at a provisional 3.3e-8 s per count (about 0.5 to 1 ms
   per task).
   - The charge goes under the allowance through the `structural` budget counter, and the raw count is recorded in
     `meter.c['guide_infer']`. That key is absent when NEURO-A is off, so solves without it stay byte-identical.
   - A separate budget counter needs rei_native's 7-entry BUDGET table extended (native search exactness); that is
     proposed for the native branch as accounting v9.

## Frozen rule (primary arm NA = run 2)
Run on Verda: native3 with claude/enum-opcost merged, fresh state, every task in its own exam(). Sets: dev592,
dev83, SM55.

NEUROA (run 2) goes into the single-shot default if and only if ALL of the following hold:
1. work 10 s: hidden-valid(NA) >= hidden-valid(B) on EACH of dev592, dev83 and SM55;
2. work 10 s: total hidden-valid(NA) > total hidden-valid(B);
3. work 10 s: total wrong fits(NA) <= total wrong fits(B);
4. the unit gate passes (tests.test_neuroa, test_profiles, P0 unit tests, native op_cost equivalence where present);
5. a replicate of NA on dev83 at work 10 s gives identical rows;
6. **wall 10 s on dev83: hidden-valid(NA) >= hidden-valid(B)** (now gated).

The rule stays as written whatever the owner decides about wrong-fit tolerances. NA1 (run-1 settings) is reported as a
reference; its rows should reproduce run 1 under the same backend. Otherwise NEUROA stays an off-by-default extra and
NEURO-A dev iterations end.

## Projection (stated before the run)
- **Work 10 s:** NA keeps most of run 1's +10 (215 to 219 total).
- **Wrong fits:** 11 to 13. The guard can only fix a bidir overfit when a better fit exists, as in mbppplus/760;
  shallow overfits with no alternative stay.
- **Wall 10 s on dev83:** NA 30 to 33. Native bidir restores throughput to about B's, and run 1 gained +5 at work 10 s.
- **Most likely failure:** rule 3 (wrong fits) by one. Rough chance of passing all six: 40 to 50 %.
