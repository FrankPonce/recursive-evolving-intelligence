# CASES-1: the teacher chooses the lesson's cases (development check on LESSONS-3's spent 80; plan, frozen before the run)

**Status:** frozen by the commit that adds this file with `cases1.py`, `verda_cases1.sh` and `tests/test_cases1.py`,
2026-12-23. Builder: neuro-a. Launch: the main session, once.

**This is development evidence only.** The 80 concepts are spent, and the mechanism was shaped by LESSONS-3's
diagnoses on these same concepts. A gain here can only justify a test on fresh concepts.

**Why:** LESSONS-3's diagnosis 5 (`../LESSONS-3/PROPOSAL.md`) looked at the 22 gate-rejected steps.
- The lessons show inputs from the concept generator's narrow range, and the gate tests the wide range: gate inputs lay
  outside the generator's envelope in 22 of 22 steps.
- With 8 cases chosen from the teacher's wide pool, one 10 s solve built 6 of the 22 steps exactly. The original 8
  cases built none.

## The switch

`rei/lessons.py`: `CASE_SELECTION` (off by default), `N_CASES = 8` (fixed now; 16 built 5 of 22, against 6 for 8), and
`teacher_cases(pool, n)`, the same choice as diagnosis 5:
- the empty input if present;
- for yes/no steps, the two answers alternated;
- otherwise new outputs first;
- ties broken by new lengths, then by the largest number.

**The pool:**
- 200 wide concept inputs from the custodian's `draw_hidden` with the seed `'lesson-pool'`, run through the witness to
  the step.
- Every visible, hidden and gate input of the step is removed. Gate and hidden cases never choose lesson cases.
- If the pool yields fewer cases than the step showed, the step keeps its original cases (counted as `pool_small`).

## Arms (the same 80 concepts, tree and settings; each concept and arm in its own process)

| arm | what changes |
|---|---|
| SEEDED+H | LESSONS-3's chain, with `rei.lessons.keep_step` (the store with the type fallback) |
| SEEDED+H+CASES | the same, and every taught step, the concept itself included, is shown 8 cases from the teacher's pool |

**Unchanged:**
- the gate (40 cases in two rounds), the hidden cases and the relearn;
- 10 s per step, and every switch of the tree at its default;
- which steps are taught: the cases are replaced only after the skip rules have run, so both arms teach the same steps.

## Rule (written before the run)

**Measure:** the net gain per concept, SEEDED+H+CASES against SEEDED+H, paired by concept.

  net = wins − losses − 2 × (extra concepts kept wrong)

The one-sided sign test is reported. A positive net justifies a frozen test on fresh concepts; zero or below drops case
selection.

**INVALID:** a row error.

**My estimate, written before the run:**
- 6 of the 22 gate-rejected first failures were built by pool cases in diagnosis 5. Each of those concepts still has 2
  to 7 later steps, kept at about 85 % each in LESSONS-3's trace. **Expected wins: about 3.**
- Wide-range cases could also break steps that pass today with narrow cases. **I expect 0 to 2 losses.**
- **Expected net: +1 to +3, most likely +2.**

## Run

- **Command:** `MATERIAL=<the 80's staged directory> bash experiments/CASES-1/verda_cases1.sh`
- **Smoke:** `SMOKE=1` runs the builder's toys, both arms, at 1 s steps. It fails unless the CASES arm replaced cases.
- **Estimate:** 80 × 2 arms of LESSONS-3's chain plus building the pools. About 8 to 15 minutes on 8 vCPUs.
