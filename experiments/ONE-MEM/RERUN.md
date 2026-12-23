# ONE-MEM rerun (frozen before it runs; the rule is unchanged)

**Why.** The first run (om1, 1f3fec9; `RESULT.md`) is NO VERDICT, because two gates failed:
- 5 solves overshot their allowance;
- the unit suite failed on test-harness clashes and one leaked setting.

That record stays as it is. This rerun asks the same question under the same rule.

**The rule:** unchanged from `PLAN.md`. The owner's net-gain rule: net score above 0 against ONE, and a one-sided
paired sign test over the distinct tasks that change, p < 0.05. The verdict is goes forward, promising or dropped.
Stated next to it, as before: the score without exact recall and every set whose net is negative. The target readings
are eval L3, learn L2 and cold L3. The disclosure stands: these streams suggested the mechanism.

**What changes, and nothing else:**
1. **The overshoot fix** (`rei/onerei_memory.py` `run_guarded`, the only mechanism change). Under a work budget, an
   activated memory does not start when the allowance left is below twice its recall cost per input element times the
   length of its input. A stored program's run is charged as one event when it returns, so the call that crossed the
   allowance was charged in full (om1: 5 solves, 0.086–0.139 s over).
2. **The test fixes:** scripts loaded by path under unique names, and test_profiles restores `REI_BACKEND`.
3. **The ONE arm is run on this same tree, all 8 streams.** The branch now sits on main 59f072c with the Rust core
   (NATIVE-CORE). That changed 30 solver and native files since lr1's 77db0c3, so lr1's rows are no longer guaranteed
   to be the baseline. With `LR1` given, the comparison with lr1 is reported only (`lr1_comparison.json`). The identity
   gate is therefore replaced by generating the reference here (`verdict.py --same-tree`).
4. **The unit suite runs before the arms, and the job stops if it fails.** No arm runs on a failed unit gate. The known
   environment failures are accepted by `experiments/ONE-REI-2/unit_gate.py`; numpy is installed first.

**Gates:**
- the unit suite (stops the job);
- all streams and sessions, with the same solves in both arms;
- no errors;
- determinism: ONE-MEM rerun of S0-S3:XYZW;
- charged work: no solve above its allowance + 0.05 s, recall included.

**Job** (`verda_one_mem.sh`, SMOKE=1 first): the native build; the unit suite alone; then ONE-MEM and ONE on 8
streams and one determinism rerun, 17 processes. **Staged:** the frozen commit's archive with data/dev; `LR1`
optional.

**Expected time:**
- 16 vCPU: the unit suite about 25–35 minutes (om1's took 23 minutes), then the arms about 50–60 minutes. About
  1.5 hours.
- 8 vCPU: about 2.5 hours (lr1 ran 16 streams there in 55 minutes; memory adds recall and operators).

## om2 (2026-12-23): stopped at the unit gate, no arm ran
Job om2 ran 319c371 on 16 vCPU. The smoke passed. The full unit suite, run in **one process**, had 3 failures and 8
errors in test_native_run, test_seq_limits, test_to_python and test_work. The job stopped there as designed. **No arm
ran: there is no result, and the rule is untouched.**

**Cause: test modules, not REI code.** test_filter1, test_filter1b and test_filter1b_diagnosis call
`backend.apply('python')` in `setUpModule` and never switch back. `backend.apply` records an explicit choice that every
later `Rei()` respects, so every module after them in the same process ran on the Python backend. Work mode then
installs no native runner (`cosmos.execute` without `runner`), and the four modules' native tests fail. In nf2, one
process per module, they passed. **Fix:** the three modules restore the previous backend in `tearDownModule`. Checked
locally: after the three run, nothing is left applied, so the next `Rei()` chooses its default again (native3 on
Verda).

## Refreeze (only the unit gate changes; rule, arms and everything else as above)
1. **The four modules om2 stopped on run first, each alone:** test_native_run, test_seq_limits, test_to_python,
   test_work. The job stops if one fails; their Rust-backed tests only mean something on Verda. Locally test_work
   (11) and test_to_python (6) pass alone; test_native_run and test_seq_limits skip without the native build.
2. **Then every module in its own process:** `experiments/NATIVE-LOOKUP/suite.py`, as job nf2. A failing module is run
   once more alone and the second outcome counts.
3. **Gate** (`unit_gate_modules.py`):
   - no module fails, apart from the known set: engine/tests/test_eh2a1.py, which fails on main too;
     tests/test_paper_sources.py only if the archive has no git history; the numpy modules only if numpy could not be
     installed;
   - **a module that ran 0 tests counts as failed** (suite.py itself treats that as passing);
   - the job stops on failure, and no arm runs.
