# ARGCOMP-1: argument-preserving composition: result (2026-12-22)

**Verdict under the frozen rule (`PREREG.md`): ARGUMENT-PRESERVING COMPOSITION GAIN ESTABLISHED.** Development evidence.

- TAUGHT+AC solves 5 fresh compositions that TAUGHT misses. All 5 programs call the acquired procedure through a
  transformed argument, and none is solved in the ablation replay without the procedure (one was required).
- Distractor wrong fits are 0 in both arms (not higher was required).

**The two string tasks of the ten were never posed correctly, in any arm** (see "A harness defect"). The verdict rests
on integer tasks only and does not depend on them, but "6 of 10" understates what was testable: it is 6 of 8.

Run once at `46e61a4` on Verda (AMD EPYC 9655, 8 workers, 5 min) after a clean smoke: native3, accounting v8, work
10 reference s per solve, learning off, 0 errors. Aggregates: `results/verda/fresh` and `results/verda/cs1`.

## Fresh tasks

| arm | compositions, of 10 | distractors, of 4 | wrong fits | solved by the new stage |
|---|---|---|---|---|
| BASE | 0 | 1 | 0 | 0 |
| FIXED | 1 | 1 | 0 | 0 |
| TAUGHT | 1 | 1 | 0 | 0 |
| BASE+AC | 0 | 1 | 0 | 0 |
| FIXED+AC | **6** | 1 | 0 | 5 |
| TAUGHT+AC | **6** | 1 | 0 | 5 |

- **Gains over TAUGHT:** evens, pos, mod3, minsq, posmax. FIXED+AC gains the same five over FIXED.
- **Already solved without AC:** double. TAUGHT found it as the window sums added to themselves.
- **Integrity:** BASE+AC equals BASE on every task, in program and correctness.
- **Export:** posmax, compiled to standalone Python with the acquired procedure as a dependency, passes 25 of 25 hidden
  and 4 of 4 scaling cases in the sandbox.
- **Execution work** of the found programs grows linearly with length and does not depend on k (minsq: 280, 544 and 1,070
  node visits at lengths 32, 64 and 128).

**CS-1's tasks (descriptive; the mechanism was debugged on them).** Compositions go from 4 to 5 of 10 in both procedure
arms (sq); wrong fits stay at 1. On k3 the stage answers before deduce does, with a correct but costlier program (1,292
node visits at length 128, against 266 for deduce's).

## Authorship caveats

1. **One author.** The same session wrote the tasks and the mechanism, and had the mechanism's shape in mind when
   choosing the transforms. The tasks were frozen first (`295838b`), but they are not independent. The result shows that
   the mechanism works on transforms REI's pools hold, not how often real tasks have this shape.
2. **A late addition.** x + x and x * x were added after the task freeze, because CS-1's sq failed without them. They put
   double and minsq within reach. Double is not a gain; minsq is. The other 4 of the 5 gains do not depend on it.

## Why four compositions were missed

Diagnosis after the run, on spent tasks, from code reading and light checks. Nothing was tuned on them.

| task | class | reason |
|---|---|---|
| abs | composition (candidate generation) | the pool builder samples elements 0 to 99, where `abs(x)` equals x, so bare `abs` is dropped as a duplicate and never proposed. All 118 cores ran, so it is not budget; the hand-written program passes every case, so it is not representation |
| maxabs | composition (candidate generation) | the same missing `abs` transform, under `d_max` |
| upper | harness defect | the string was never encoded, so every candidate failed on the first case. With the input encoded, the stage finds the correct program at its 16th core |
| spaces | harness defect | the same; found at the 15th core once encoded |

The author had told the main session that |x| was a transform the pools were expected to contain. That was wrong.

## A harness defect in the string tasks (ARGCOMP-1 and CS-1)

- **What happens.** The runners pass raw strings together with declared types (`experiments/CS-1/common.py`,
  `solver_task`). `rei.lang_str.solve` encodes raw strings only when no types are declared, so these tasks reached the
  solver unencoded and every string operator refused them.
- **Affected.** `A-upper` and `A-spaces` here, `C-digits` and `C-vowels` in CS-1, in every arm. Integer tasks are not
  affected, and neither experiment's verdict depends on a string task.
- **Why it was missed.** The unit test for `C-digits` encodes the task itself before calling the stage, so it passed
  while the real solve path failed.
- **Status.** Not fixed here. A fix exists in `e053512` on `claude/typed-synth`, which was not merged. It changes what
  `Rei.solve` does with raw strings that carry declared types, so it is a separate change to approve. Harnesses that pass
  only the cases, or encode first, are not affected.

## Where the stage's work goes

- The stage keeps to its share: on evens it found the program after about 0.12 reference s of its own work.
- The whole solve still took 5.4 s, because the single-shot default then searches for alternatives. That re-enters the
  plan, and the stage with it: six times in the replayed solve, each time with a tenth of a smaller budget.

## Integration (after the run)

- Argument-preserving composition is now part of the educated profile, `rei.lesson.educated()`. Opt out with
  `educated(arg_composition=False)` or `REI_EDUCATED_ARGCOMPOSE=0`.
- REI's defaults never enter the educated profile. `tests/test_argcompose.py` checks that an ordinary Rei returns the same
  programs, routes and work units before and after the profile was used, even one that holds a registered procedure.
- **To reproduce CS-1 or ARGCOMP-1** from a later commit, set `REI_EDUCATED_ARGCOMPOSE=0`. Their runners enter
  `educated()` in every arm, and it was the language alone when they ran.

## Not addressed

Index-of-max (argmax), k inside a loop body (avg), a literal character set (vowels) and thresholds beyond the element
pool (count over 10).
