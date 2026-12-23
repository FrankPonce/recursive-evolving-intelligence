# ONE-MEM result (2026-12-23): NO VERDICT (two gates failed)

**Frozen rule:** `PLAN.md` at 1f3fec9: the owner's net-gain rule with a one-sided paired sign test over distinct tasks.
**Run:** job om1 on Verda by the main session, once. Output outside git: `rei-build/om1/out/results/one-mem/`.
Aggregates here: `results/verdict.json`. The ONE arm is lr1's rows on 77db0c3. The identity gate held, so that baseline
is valid.

## Verdict under the frozen rule: NO VERDICT, and it stays that

Two gates failed:
1. **Charged work.** 5 solves, all in stream YZWX, learn level 2, sessions 6–7, were 0.086–0.139 reference s over
   their 10 s allowance (the gate allows 0.05). All five ended with no answer, so none adds to the score.
2. **Unit suite, run alone before the arms:** 1 failure and 11 errors. None comes from REI's behavior (diagnosis
   below).

Every other gate held:
- all 8 streams and sessions present, with the same solves as ONE;
- no errors;
- determinism: the ONE-MEM rerun was identical;
- identity: this job's ONE stream equals lr1's rows.

## What the run shows (descriptive, not a verdict)

| | right | wrong |
|---|---|---|
| ONE (lr1, 77db0c3) | 1807 | 43 |
| ONE-MEM | 2014 | 60 |

- **Net score +173** against ONE, positive in **8 of 8** streams (+2 to +31).
- **Distinct tasks:** 50 better and 19 worse, one-sided sign test p = 0.00012. The stream sign test, a reading, gives
  8 of 8 and p = 0.0039. The rule's two conditions would both have held.
- **Without exact recall:** +183. Exact recall answered 391 rows, 381 right and 10 wrong. None of them was the same
  visible task met again; every exact recall was a memory of another task.
- **Target readings:**
  - eval level 3: net +43; right 59 against ONE's 16;
  - learn level 2: net +55;
  - cold level 3: net +27.
- **Gains by group:** 236 rows (50 tasks) with a memory of a related task; 17 rows (11 tasks) with neither.

### Losses, with the same weight
- **A set that gets worse: eval controls, net −13** (9 rows lost, 10 gained). **None is caused by recall work:** all 9
  lost rows are wrong answers, not missing ones.
  - **S2-B-C-10 in 5 streams (−15):** exact recall returned a stored program that fits the control's visible cases but
    not its hidden ones. The memory was right on its own source task.
  - **S2-B-C-05 in 2 streams (−6):** compose1 found another wrong program. No memory was in the answer, but 4 were
    activated and recall took part of the allowance, so the search went differently.
  - **S1-B-C-06 in 2 streams (−4):** ONE gave no answer; ONE-MEM answered wrong with an activated memory, through
    conceptgraph-v1 and bidir.
- **Losses by group:**
  - 37 rows (16 tasks) where no memory was activated or used, but recall ran. The search had the allowance minus
    recall's work, and the learning history differs between the arms.
  - 9 rows (3 tasks) with memories activated or used.
- **Wrong answers rose from 43 to 60.** 28 wrong rows used a memory; in 2 of those the memory was itself wrong on its
  source task's hidden cases.
- **Recall:** the cap was never hit. Recall work grew from 0.014 to 0.107 reference s per solve between sessions 1 and
  8, with 77.8 memories stored by the end (at most 0.150 s).
- **Work outside the allowance** (the Learner's evidence check, metered but not charged): ONE 0.021 → 0.181 s per
  solve, ONE-MEM 0.007 → 0.053 s. It is smaller in ONE-MEM because exact recall answers before the check.

## Diagnosis of the failed gates (after the result)

**1. The overshoot: a memory operator's run is charged as one event.**
- Work mode charges an executed program's nodes when the execution returns (`rei/work.py` `counting_execute`, and
  the native kernel's `execute_one`). Exhaustion is checked at candidate boundaries.
- An activated memory is a whole stored program run as one operator. Inside the search it may run on an intermediate
  list larger than the visible inputs. The call that crosses the allowance is charged in full.
- In lr1, ONE's largest overshoot over 2,339 exhausted solves was 0.0011 s. In om1 only 11 of 2,191 exhausted solves
  overshot by more than 0.002 s, all in YZWX's late sessions with 71–82 memories stored.
- **Fix** (`rei/onerei_memory.py` `run_guarded`, the only mechanism change):
  - recall already runs each memory on the visible inputs; it now also records the memory's cost per input element;
  - under a work budget, an activated memory does not start when the allowance left is below twice that cost times
    the length of its input. Refusing is an ordinary evaluation failure;
  - checks of a result, outside a work budget, always run.
  - It cannot be measured on the native backend locally. The rerun's charge gate is the check.

**2. The unit failures: harness clashes and one leaked setting, not REI.**
- **test_one_rei2 (9 errors):** it imported ONE-MEM's `verdict.py`. Both tests did `import verdict`, and the first one
  loaded serves both.
- **test_repro_pilot1:** "module 'run' has no attribute 'run'". The verdict scripts load `cascade.py`, which imports
  MBX-A0's `run.py` as `run`; the test then got that one.
- **test_specgap:** "module 'score' has no attribute 'score'". test_bare_step imports another `score` at collection.
- **test_seqops_native.test_layer_native_equals_python_path:** `tests/test_profiles.py` sets `REI_BACKEND=python`
  in `os.environ` and never removes it. test_seqops_native runs later and checks the native layer in a child process,
  which inherited the variable and ran on the Python backend, so "the layer really ran on the native ports" was False.
  Alone the test passes (og23: 4 of 4).
- **Fixed in the tests:**
  - the verdict tests and test_repro_pilot1 / test_specgap load their scripts by file path under unique names;
  - test_profiles restores `REI_BACKEND`.
  - In one process, test_bare_step, test_one_mem, test_one_rei2, test_repro_pilot1 and test_specgap now pass in
    sequence, and no `REI_BACKEND` is left behind.

## Limits
- These 8 streams are where the gap was found and where they suggested the mechanism: development evidence.
- The verdict is NO VERDICT. The numbers above are descriptive.
- A frozen rerun with the overshoot fix follows; this record does not change.
