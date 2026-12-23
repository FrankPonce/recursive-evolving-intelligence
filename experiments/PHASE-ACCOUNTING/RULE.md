# Item 1, scheduler phase accounting: frozen rule (written 2026-12-22, before any benchmark result)

Baseline: main 85a378f. LIB-BOUND v1 is the lifelong default: every solve is split 60/40 into a bounded phase and a
reserve phase (the promised fallback). The bounded phase was limited only by the `seconds` it was handed, not at the
work meter, so it could run the whole allowance and the reserve phase then never started.

## Switches (both off by default)
- `REI_PHASE_METER=1`: the bounded phase's work share is enforced at its meter (`rei.scheduler.metered_phase`).
- `REI_PHASE_ELIGIBLE=1`: split only when something the bound removed runs on at least one of the task's visible inputs;
  otherwise one phase with the whole allowance. The check's executions are charged to the solve.

## Arms (lifelong, 8 dev592 streams x 8 sessions, work 10 s, native3)
BASE (current default), METER (`REI_PHASE_METER=1`), BOTH (both switches).

hidden-valid = learning hidden-valid + cold + eval L3 + controls; wrong fits = learning + exam wrong generalizations
(the measures of VOCAB-P7 and LIB-1).

## Rule
Gates, all required:
1. Default rows (both switches off) identical to main on dev592 / dev83 / SM55, single shot, work 10 s, and on one
   lifelong stream.
2. Single-shot rows with both switches ON also identical to main on the same sets (no phase split happens there).
3. `tests.test_phase_accounting` passes on the benchmark machine: the replayed VOCAB-P7 loss (SM0-D3-reset3-P) is lost
   today and recovered with the eligibility check; a saved, restarted and continued REI equals an uninterrupted one.

Adoption, judged separately for METER and for BOTH against BASE: lifelong hidden-valid not lower in total, and wrong fits
not higher in total. Per-stream changes are reported for every arm and do not decide.
- If exactly one arm passes, that arm becomes the lifelong default.
- If both pass, the one with more hidden-valid; on a tie, METER (the smaller change).
- If neither passes, both switches stay off.
