# ONE-REI-2: the prepared switch (branch `claude/one-rei-2-switch`, NOT merged)

Merge only if the frozen rule (PLAN.md) passes, after one identity check. Prepared before any result.

## What it changes
- `rei/defaults.py`: `LIFELONG_ONE` (environment `REI_LIFELONG=one | ll`, default `one` on this branch) and
  `lifelong_one(rei)`. It applies to a REI in lifelong mode that was built with every constructor argument at its
  default, has no CTX configuration, is not driven by a caller's own `onerei.Learner`, and is not turned off with
  `rei.lifelong_one = False`. It never applies under `REI_LEGACY_DEFAULTS=1`.
- `rei/lifelong_one.py`: such a REI's `solve`, `learn` and `consolidate` run ONE REI's loop exactly as
  `experiments/ONE-REI-2/run.py` runs the arm ONE: the single-shot profile through the Learner's bounded offer, each
  solve in its own `exam()`, learning into the Learner (no semantic memory), and consolidation with the latest level.
- `rei/solver.py`: three hooks (at the top of `solve`, `learn` and `consolidate`) plus `_default_config`, recorded at
  construction.
- `rei/work.py`: under a work budget, the lifelong default's outer `solve` call passes through the meter, so the inner
  single-shot solve is the metered solve and the Learner's eligibility check is charged outside the allowance, as in
  run.py. This is an accounting change for switched-on REIs only. Every other REI is metered as before.
- `rei/onerei.py`: a caller's `Learner` marks its REI (`_onerei_driven`), so the default never adds a second one.

## The way back, with one variable
`REI_LIFELONG=ll` (inherited by spawned workers) gives today's lifelong default. `defaults.LIFELONG_ONE = False`
does the same in-process, and `rei.lifelong_one = False` does it for one REI. CTX runners (`cascade.py`, CTX-1b) keep the
earlier machinery either way. A checkpoint pickled before the switch has no `_default_config` attribute, so it keeps the
earlier path.

## Checks before merging a PASS
1. **Identity:** `python3 -I experiments/ONE-REI-2/identity.py <or1>/one --io data/dev` (native3, work 10 s, stream
   S0-S3:XYZW, 8 sessions) must print `"identical": true` against the frozen run's ONE rows. Locally (Python backend,
   smoke tasks, work 0.3 s, 4 sessions including a returning family) it was identical on all 50 rows. The `work.py`
   change above was needed for that: without it, programs matched but charged units did not.
2. **Tests:** `tests/test_lifelong_one.py`, and the full suite (on Verda, with the known environment failures). Locally
   these passed with the switch on: tests.test_lifelong_one, test_onerei, test_one_rei2, test_solver, test_admission,
   test_life, test_profiles, test_defaults_libbound, test_libbound, test_work, test_exam_independence and test_v7 (69
   tests, 1 skipped); and every other module that builds a bare `Rei()` (test_abstract1, test_backend,
   test_const_compose, test_curiosity, test_filter1, test_filter1b, test_filter1b_diagnosis, test_meta1, test_mh2,
   test_multihyp, test_neuro_c2, test_parallel_batch, test_seq_default, test_transfer0). Five of those (test_meta1,
   test_mh2, test_multihyp, test_neuro_c2, test_transfer0) exercise one mechanism on a bare REI and failed with the
   switch on (7 tests: each solve then ran in its own exam, which resets META-1's bank, and through the single-shot
   profile). They passed with `REI_LIFELONG=ll`. They now pin the earlier path for the module (`setUpModule`:
   `LIFELONG_ONE = False`) and pass (42 tests); what they test is unchanged. The full suite on Verda may find more such
   modules: pin them the same way only if they test a mechanism rather than the lifelong default.
3. **Gate 0** (`experiments/GATE-0-determinism/gate0.py`) after the accounting change in `rei/work.py`, as AGENTS.md asks
   for accounting changes.
4. The records of the merge: `docs/results-ledger.md`, `docs/experiments-index.md`, `HANDOFF.md`; and the README's
   description of a bare `Rei()`.

Earlier experiments that used a plain default `Rei()` in lifelong mode reproduce with `REI_LIFELONG=ll`, as earlier
defaults reproduce with `REI_LEGACY_DEFAULTS=1`.
