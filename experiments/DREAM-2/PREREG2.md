# DREAM-2 iteration 2: preregistration (frozen 2026-12-21, after RESULT1.md and before any iteration-2 number)

**Why.** In iteration 1 the study helped (total 405 -> 416), but lifelong S1 and S2 were lower. The rows show search
displacement at the task (`RESULT1.md`). Single-shot lost nothing. This is the one allowed iteration; everything not
listed here is unchanged from `PREREG.md`.

## Changes (only these)

1. **Bigger study.** Iteration 1 used 19 min of its 65-min boxes. Exercises per level are now L1 650 (every list skill),
   L2 3,000 and L3 3,000, with the same boxes (15 / 25 / 25 min) and the same rules. The re-distilled store
   (teach_store_v2, rebuilt from this study) keeps v1's 64 entries plus at most 32 new ones, distinct, at most 8 per
   operator, as before.
2. **Lifelong fallback for v2's new entries (option b).** In the lifelong profile, REI's ordinary solve runs exactly as
   the current default: TEACH v1's gate, on the full allowance. Only if it returns no program, and allowance remains,
   does a second solve run on the remaining allowance, with the gate over v2's 32 NEW entries only. Those entries join
   REI's library only when the fallback offers them. Every solve BASE finds is therefore found identically, with the
   same charges; the fallback can only add solves (which then enter learning).
   Implementation: `rei.teach.installed_fallback`. The same placement as NEURO-C2 run 2 (`unused`).
3. **Single-shot is unchanged from iteration 1:** the full teach_store_v2 gate (v1 + new entries) in place of v1.

## Arms

| arm | single-shot | lifelong |
|---|---|---|
| BASE | main default (TEACH v1) | main default (TEACH v1) |
| D2b (primary) | teach_store_v2, full gate | default + fallback over v2's new entries |
| D2a (secondary) | teach_store_v2, full gate | main default (TEACH v1): equal to BASE by construction, not rerun |

The sets are as in PREREG: single-shot work 10 s dev592 / dev83 / SM55 and wall 10 s dev83; lifelong 8 dev592
streams.

## Frozen rule (decision order)

1. **D2b ships** (single-shot loads teach_store_v2; lifelong loads v1 plus the fallback over v2's new entries) if
   PREREG section 5 (a)-(d) holds for D2b against BASE:
   - no single-shot set and no lifelong group lower;
   - higher in total;
   - wrong fits not higher in single-shot and in lifelong;
   - unit gate OK (+ `tests.test_dream2` covering the fallback).
2. **Otherwise, D2a ships** (single-shot loads teach_store_v2; lifelong keeps v1 exactly) if, for the single-shot sets
   against BASE:
   - no set is lower;
   - the single-shot total (the 4 sets) is higher;
   - single-shot wrong fits are not higher;
   - the unit gate is OK.

   Lifelong is unchanged by construction.
3. **Otherwise nothing ships;** v1 stays everywhere.

No rerun, no re-tuning, and no third option counts toward this decision.
