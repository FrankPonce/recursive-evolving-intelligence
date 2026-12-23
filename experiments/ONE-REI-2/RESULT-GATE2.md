# ONE-REI-2 follow-up gate (GATE2): result (2026-12-22): FAIL, the switch is not merged

**Rule:** `GATE2.md`, frozen at b4041a0, with two runner fixes before anything was measured (b50ff1c, 9d4b21b). **Run:**
og23 on Verda by the main session, code 9d4b21b. Output outside git: `rei-build/og23/out/results/one-rei2-gate2/`.
ONE-REI-2's own verdict stays NO VERDICT; nothing here changes it.

## Verdict under the frozen rule: FAIL

| check | result |
|---|---|
| part 1: no test fails in B or C that does not fail in A | **fail** as computed: 2 tests in C (test_solver: test_named_abstractions_are_operators, test_relevance_offers_a_subset_and_forgets_unused) |
| part 2.1: native identity, plain `Rei()` against the frozen ONE rows | **fail**: 21 of 808 rows differ |
| part 2.2: run.py ONE on C against the frozen ONE arm | pass (808 of 808 identical) |
| part 2.3: Python identity (smoke) | pass |
| part 2.4: Gate 0 on C | pass |
| part 2.5: single shot, C against M, 724 tasks | pass (all rows identical) |

## Diagnosis (read-only, after the result)

**1. Native identity: a scoring wrapper, not a different solve.** The 21 differing rows differ only in `hidden_ok`.
Program, route, units and library additions are identical on all 808 rows. All 21 are deduce answers: 21 of the 23
deduce answers the frozen run scored right.
- The cause: a single-shot solve returns a check, `ok`, that re-enters the single-shot profile when it is called. It
  asks for the REI's mode **at the time of the check** (`ok_in_profile` in `Rei.solve`).
- `rei/lifelong_one.py` sets the mode to single-shot only for the duration of the solve, then restores it to lifelong.
  A caller who checks the answer afterwards (`identity.py` for hidden scoring, and for the visible check before
  learning) therefore checks it outside the profile. A deduce program that uses the profile's operators then fails.
- In `run.py` the REI is in single-shot mode throughout, so its check passed.
- Confirmed locally on one of the 21 tasks (S0-A-L1-08, Python backend, one solve): the same program fails both the
  visible and the hidden check with the mode restored, and passes both with the mode set to single-shot during the
  check.
- So in the plain-`Rei()` path the visible check before learning also failed on these rows, and those programs were
  not learned. In this stream that changed no later row.
- **For the switched default this is a real defect.** Any caller that checks an answer would get False for correct
  deduce answers.

**2. test_solver in C: not a regression; the gate's attribution was wrong.**
- In the full suites, both tests failed in **all three** trees, A, B and C. Each asserts that a wall-clock solve of
  5 s finds a program, and the three suites ran at once on one machine.
- Run alone, they passed in A, B **and C**.
- C's rerun alone failed on a **different** test, `ExamTest.test_warm_process_fills_engine_caches` (`macfac._CACHE`
  0, not > 1000), which had passed in C's suite.
- The second runner fix had made a module's rerun clear its failures only if the whole rerun ended in OK. That one
  test kept both SolverTest failures counted, though the rerun showed both pass.
- The warm-process test itself:
  - `warm_process()` warms caches with a throwaway plain `Rei()`. On the switch branch that REI now runs ONE REI's
    loop: the single-shot profile, in an exam.
  - It fills the macfac cache with the Python backend whether the switch is on or off (1,887 entries, checked
    locally).
  - On Verda's native backend, run alone, it left the cache empty.
  - In A and B it passed alone. I could not run the native backend locally (no Rust build here).
  - **Reading: a real, minor effect of the switch.** Warming no longer runs the path it was written for. Process
    caches are uncharged, so charged results do not change (part 2.2 is identical). It is fixed below by warming
    with the earlier path.

**3. test_context.test_dependency_complete_memory_persists_and_runs: fails in A and B, not in C.** It needs
wall-clock solves to find programs that call a named entry. Under the load of three concurrent suites they did not,
in A and B. Run alone it passed in A and B (5 of 5), and it passed in C's suite. **Reading: load-dependent, not
related to the change.**

**The other failures outside the known set:**
- test_repro_pilot1 ("module 'run' has no attribute 'run'") and test_seqops_native fail in all three suites and pass
  alone in all three (1 of 1 and 4 of 4). They depend on the suite's load or order, the same in A, B and C, and are not
  regressions. The exact mechanism of each was not read here.
- test_pool_startup did not fail in og23.

## What follows
A fix (`lifelong_one.solve` returns a check that runs in single-shot mode; `warm_process` warms with the earlier path)
and a new frozen check (GATE3), drafted on `claude/one-rei-2-switch`, to be frozen on origin/main once RELATIVE-1 has
landed. GATE2's files are unchanged.
