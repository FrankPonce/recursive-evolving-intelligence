# SCREEN-1: which reasoning strategies deserve a role in studying mode? (development screen)

Written 2026-12-18, before the run. Requested by the advisor after DEV-4, which showed that decomposition never got to
run inside the 10 s pipeline: "test the decomposer independently with meaningful budgets, then decide where it
belongs".

## Method (`screen.py`)

- Every author concept of the 10 development families (G0, J0-J2, K0-K2, M0-M2) is posed as a task by itself, with 8
  visible random curriculum-like cases (as in LANG-1). That gives 60 concepts, of which those whose source has an
  `if … else` expression are tagged *conditional*.
- Each of 5 strategies runs **alone**:
  - `deduce`;
  - `bidir` (enumerator + witnesses);
  - `dec1` (decompose-v1);
  - `dec2fix` (decompose-v2 with the completeness fix);
  - `dec2ndfix` (the same without COGITO).
- Each runs on a fresh fork of checkpoint 14, with language v2 and extras, no library and no memory.
- **Budgets escalate 10 → 30 → 120 s**, stopping at the first budget whose program fits the visible cases. CPU and
  wall time are recorded.
- **Evaluator-only checks** of the program found:
  - `raw`: 50 curriculum-like inputs;
  - `wide`: 50 inputs in −50..250 with 0-12 values; a check of identification, e.g. the digit-length trick.

## Readings (fixed before the run)

A strategy is **included in STUDY-1's studying phase** if either holds:
- it is correct (`raw`) at ≤ 120 s on at least 2 concepts that no other strategy solves at any budget (a unique
  contribution);
- **or** it has the most `raw`-correct concepts at 120 s.

Otherwise it is left out of studying (it stays available to normal reasoning as today).

**Descriptive:**
- solves at each budget;
- conditional concepts;
- fits that are `raw`-wrong (identification failures);
- `wide` among `raw`-correct (generalization beyond the training range);
- CPU per strategy.
