# After LESSONS-3: why B gained nothing, and one idea (proposal, not built)

**Status:** descriptive and a proposal, 2026-12-23. Nothing here is built. It rests on trace3 (`results/trace/`; the
replay matches ls3c on 80 of 80), the LESSONS-3 rows, the code, and one diagnostic script still to run (`diag4.py`).

## Where the 47 missed concepts fail (SEEDED+H, the 80)

**First failing step:**

| class | count | what it looks like |
|---|---|---|
| **found, rejected by the gate** | **22** | 17 element steps, sizes mostly 4 to 8 nodes, many on rows or nested values |
| not found in the work budget | 19 | 13 outer, 6 element |
| final join failed, all pieces kept | 4 | |
| passed the gate, not stored | 1 | see below |
| a child piece missing | 1 | |

127 of 181 failed steps are unreachable, so one early miss kills the rest of the chain. Every one of the 22
gate-rejected steps had already been relearned once, with the gate's mismatches added, and was rejected again on new
cases.

## Why B (counterexample retry) made 72 rounds and gained nothing

**What the code shows, and it is enough to doubt B's test:**
- **B ran only together with A.** Every retry went through `first_solve(..., a)`, so half of each retry's budget went
  to the lesson search, which on these steps finds the same wrong fits or nothing.
- **Little budget was left.** The gate-rejected steps had spent 5 to 10 s before their first rejection. With A taking
  5 s up front, the retries shared about 5 s: at most 2.5 s each, of which about 1.2 s went to the solver.
- **One round per step.** 72 rounds on 65 retried steps is 1.1 rounds per step. B's loop ends after a single round only
  in three ways:
  - the retry found nothing;
  - the next new gate set passed;
  - less than 0.5 s was left.

  B gained no concept over SEEDED+H+A, so the rounds either found nothing or passed steps that did not help their
  chain. **The rows do not separate these.**

**So B was never tested on its own terms,** and the rows cannot say whether the fitting programs were wrong because of
the cases or because of reach. `diag4.py` measures that for each of the 23 steps (22 gate-rejected, 1 not stored),
replaying SEEDED+H exactly up to the step:
- **Cases:** distinct inputs and outputs; a constant answer; the yes/no balance; how far the gate's inputs lie outside
  the visible ones (list lengths, number range, the empty list).
- **The plain gate again:** it must reproduce the rejection.
- **Counterexample rounds without A,** logged per round: budget, found, whether the program is new, pass, exact.
- **An ambiguity probe:** a 5 s full-table forward enumeration with the step's own pieces visible. It counts how many
  programs fit the visible cases and how many distinct behaviors they show on the gate's inputs. It also checks whether
  any fitting program is exact, meaning the right one is reachable at small size, and whether the smallest one is.

**What the code already points to:** a step's visible cases are its scope's values on the concept's 8 visible inputs,
drawn from the concept's generator. Its gate cases come from the wide `draw_hidden`. For an element step the visible
cases are at most 8 element values, shuffled. So the lesson shows a narrow slice and the gate tests a wide one. A
4-to-8-node predicate on rows can fit 8 narrow cases in many wrong ways. That is the main session's suspicion, and the
code makes it likely, but diag4's numbers should confirm it before anything is built.

## "Passed the gate, not stored": a store bug, fixed

- **The step:** an element step (nested rows to a number, 7 nodes) found a program that passed the gate and was exact.
  `keep_step` then failed to store it.
- **Where it fails:** the store check runs the procedure in `rei/taught.py`'s own operator tables. Some operators exist
  only while a solve runs: a stage or specialist installs them for that solve only, for example `e_zscan` and `e_bfs`.
  Those are missing from the tables.
- **Fix (`rei/taught.py capture_ops`, called by `store`, on by default):**
  - such operators join the tables at store time, so the procedure runs the same outside that solve;
  - `REI_TAUGHT_CAPTURE=0` restores the old behavior, for exact replays;
  - `tests/test_taught_capture.py` covers it.
- **Not yet confirmed:** whether M05's step failed for exactly this reason. The run did not record the label. diag4
  runs with the fix off, and records the label and the operators missing from the tables.

## One idea: the teacher chooses cases that separate (lesson case selection)

**What it is:**
- **The teacher's position:** it has the exact step function and can draw as many inputs as it likes, from the
  concept's generator and from the wide typed inputs the gate uses.
- **Choose the 8 visible cases to separate,** instead of taking the first 8 values the concept's visible inputs give:
  - **A diverse seed:** the empty list, a singleton, negatives, a long list. Both answers of a yes/no step are balanced,
    and the outputs are as varied as possible.
  - **Up to K rounds of distinguishing inputs:** run REI's own cheap enumerator on the current cases. Where a fitting
    program disagrees with the step function on a pool input, swap that input in.
- **Unchanged:** the gate still uses new cases never shown. The teacher's extra work and answers are counted and
  reported apart.

**Why this, over the alternatives:**
- **Searching longer did not help.** A lost 3 concepts on top of H, and LESSONS-2 showed the not-found steps already use
  their whole budget.
- **A finer cut cannot reach these steps.** The gate-rejected element steps are 4 to 8 nodes, and their children are
  mostly bare, so the witness tree has nothing smaller to cut.
- **Re-teaching by another route** (another decomposition of the same subtree) is the right idea for the 19 not-found
  steps. It does nothing for a step whose right program is found but not picked.
- **For the largest class, a wrong program that fits 8 narrow cases,** choosing what to show is the direct lever.

**Research support** (all three papers were opened and read; the text was extracted from the PDFs):
- **Distinguishing inputs:** [Jha, Gulwani, Seshia, Tiwari, ICSE 2010](https://people.eecs.berkeley.edu/~sseshia/pubdir/synth-icse10.pdf).
  - An input is *distinguishing* if another program that also matches every example so far gives a different output on
    it.
  - Their iterative procedure adds such an input, with the oracle's answer, until none exists.
  - Over a finite input domain, the number of iterations is bounded by the number of distinct inputs.
  - Here the teacher plays the oracle, and REI's enumerator supplies the competing programs.
- **Distinguishing inputs from the user's own data:** [Mayer et al., UIST 2015](https://people.csail.mit.edu/rishabh/papers/uist15-flashprog.pdf).
  - Their "Conversational Clarification" builds on Jha et al., but selects distinguishing inputs from the user's own
    data rather than generating them.
  - That matches a teacher picking from its own pool of drawn inputs.
- **Teaching sets:** [Zhu, "An Overview of Machine Teaching"](https://arxiv.org/pdf/1801.05927).
  - The teaching dimension is the smallest teaching set size.
  - For a 1D threshold, passive learning from i.i.d. examples leaves an error of order 1/n, while a teacher needs only
    the two points around the threshold (TD = 2).
  - Many of the 22 gate-rejected steps are small predicates, the threshold situation in kind. The LESSONS-3 toys T2 and
    T3 were exactly that.

**Expected effect:**
- **Assumption:** each later step of a chain is kept as often as reachable steps are in this trace. That is 84 % for
  outer steps, 85 % for element steps, and 86 % for roots.
- **If case selection fixes all 22 gate-rejected first failures,** about 11 more concepts are expected to complete.
- **If it fixes half,** about 6.
- It does nothing for the 19 not-found or the 4 final-join failures.
- **The number of steps per concept matters most:** concepts with more than 4 asked steps succeed 20 of 86 times,
  because every extra step is another chance to fail. Fewer wrong fits per step raises that product directly.

**Before building:** run `verda_diag4.sh` (about 5 minutes). If the ambiguity probe shows a right program among the
fitting ones and the gate's inputs lie outside the visible ones, case selection is confirmed as the lever. If the right
program is rarely reachable, the lever is the route (another decomposition), not the cases.

## Decision rule for diag4, with numbers (fixed 2026-12-23, before dg4's result)

**Base:** the 22 gate-rejected first-failure steps that diag4 measures. A step counts only if its **plain** gate
reproduces the rejection.
- If more than 2 of the 22 do not reproduce, the replay is unreliable and **no decision** is taken.

**Per step:**
- **reachable:** the ambiguity probe finds at least one program that fits the visible cases and is exact on the hidden
  cases (`any_exact`).
- **outside:** at least one gate input lies outside the visible cases on any of three measures:
  - a list length outside the visible lengths;
  - a number outside the visible number range;
  - the empty list in the gate but not among the visible cases.

**Decision**, with n the reproduced steps:

| decision | condition | what follows |
|---|---|---|
| **CASE SELECTION** | steps both reachable and outside ≥ n / 2 | the lever is the lesson's cases; build the proposal above |
| **ROUTE** | steps reachable ≤ n / 4 ("rarely") | the right program is rarely within reach at small size; the lever is the route (another decomposition), not the cases |
| **MIXED** | anything else | report the counts; no build without the main session's decision |

**Reported, outside the rule:**
- the retries without A: steps kept and exact;
- the smallest fitting program being exact;
- yes/no balance;
- constant answers;
- the store label of the not-stored step.

If the retries without A keep at least 6 of the n steps exact, B alone deserves its own frozen test, and that is
reported.

## Where the lesson's cases come from (settled before any build)

**The teacher may use its step function to choose the lesson's visible cases,** from its own pool:
- the concept's generator;
- wide typed draws like the gate's, but from a **separate seed** (`'lesson-pool'`).

**The gate's cases stay freshly drawn** from their own seeds, as now. They are **never fed back into the lesson**: no
gate case, and no counterexample from a gate, becomes a visible case. This differs from B, which added the gate's
failing cases. Under this proposal a gate stays a test only.

**The teacher's choices are counted and reported apart:** pool size, enumeration work, and the cases shown.

**What a solver without a teacher could still do:**
- It can find distinguishing inputs itself: inputs where two programs that fit the cases disagree, as in Jha et al.
- Without the step function it has no outputs for them. It can ask, as an oracle query in the sense of ASK-1, counted
  as teacher help.
- Without asking, it can prefer, among the fitting programs, the one whose behavior on the distinguishing inputs most
  fitting programs share.
- Both are possible extensions. Neither is part of this proposal.

## Diagnosis 4: result (dg4 at 7ae0f24, appended after the run)

**Aggregates:** `results/diag4/`. The plain gate reproduced the rejection in 22 of 22 steps.

**Read literally, the rule says ROUTE:** the probe's `any_exact` was 0 of 22. **But the instrument was not valid for
reach, so that reading is not acted on.**
- exnihilo's enumerator keeps one program per behavior on its training inputs (engine/exnihilo/search.py 154-161,
  182-189). The probe trained it on the visible inputs only.
- Every program that fits the visible cases has the same outputs there, so at most one fitting program could be seen.
  The data agree: 18 steps with 0 fitting, 4 with 1.
- In 18 of 22 steps the probe found no fitting program at all, although SEEDED+H's own solver had found one in the same
  step. It was weaker than the solver whose reach it was meant to measure.

**What holds:**
- **Gate inputs outside the visible range:** numbers outside it in 22 of 22 steps, lengths outside in 6, and the empty
  list only in the gate in 5.
- **Weak visible cases:** the outputs are constant in 4 steps, and a yes/no step has 2 or fewer of one answer in 4.
- **Retries without A:** 8 of 22 passed a new set of 10 gate cases, but only 1 of those 8 is exact on hidden. So B
  alone misses the bar of 6, and a set of 10 gate cases lets wrong programs through.
- **Store:** M05's label is `TypeErr`, and `missing_from_tables` is empty. That refutes the missing-operator cause for
  this step. `capture_ops` stays as a separate fix.
  - The `TypeErr` comes from `seqtypes.infer_types` when the step's inputs have positions whose types differ between
    cases.
  - **Fix:** `rei.taught.store_types` falls back to a type variable, and `rei.lessons.keep_step` (for future runners;
    killtest's is frozen) uses it. `tests/test_store_types.py` covers it.
  - diag5 records the type checker's message for M05 and whether the new `keep_step` keeps it.

## Diagnosis 5: the corrected probe (plan, before the run)

`diag5.py` measures the same 22 steps, replaying SEEDED+H exactly up to each step. The later store and library fixes
are off, so the replay matches the recorded run.

1. **Reach:** the same enumerator, but trained on the visible inputs **plus the teacher's pool inputs**, so programs that
   agree on the visible cases but differ on the pool stay apart.
   - The input itself counts as a candidate.
   - Reported: fitting count, `any_exact`, `smallest_exact`, and the distinct gate behaviors.
   - `tests/test_diag5.py` shows it can return more than one fitting program where diag4's setup returns one.
2. **The direct test:** the full SEEDED+H solver at the step's normal 10 s, one solve each, on three case sets:
   - the original 8;
   - 8 chosen from the teacher's pool, diverse and balanced;
   - 16 chosen from the pool.

   For each: found, passes the gate's 40 cases, exact on hidden.
3. **Is `exact` sound?** For every program that passes the 40-case gate but is not exact, count the hidden cases it
   fails, and how many of the failing inputs lie outside the envelope of the step's values under the concept's own
   generator. Those are inputs that never occur in the step on generator inputs. The same envelope count is reported
   for the visible and gate inputs.

**The teacher's pool:**
- 200 wide concept inputs from the custodian's `draw_hidden` with the seed `'lesson-pool'`, run through the witness to
  the step.
- Inputs equal to any visible, hidden or gate input of the step are removed.
- Gate and hidden cases are never used to choose lesson cases.

**Rule:** unchanged from "Decision rule for diag4, with numbers" above (ffa4349), applied to diag5.
- **reachable** = an exact program found by (1) or by any direct test in (2).
- **outside** = diag4's measure per step.
- **Decision:** CASE SELECTION if (reachable and outside) ≥ n/2; ROUTE if reachable ≤ n/4; MIXED otherwise; no decision
  if more than 2 of 22 do not reproduce.

## Diagnosis 5, first run (dg5 at a23567c): a harness fault, no result

dg5 measured nothing: n = 0 of 23, and every row held only id, class and `outside_diag4`. The printed "CASE SELECTION"
came from 0 ≥ 0/2 and is **not a result**.

- **Cause:** `diag5.py` called `scope_inputs` from the wrong module (`diag` instead of `killtest`). The `AttributeError`
  was raised inside the target step's measurement, and `lessons3.chain`'s per-step `except` swallowed it, so no error was
  recorded. Reproduced locally on the builder's toys.
- **Fix, with the rule unchanged:**
  - The call is corrected.
  - Exceptions inside the measurement are caught and recorded (type and place only), and counted in `errors`.
  - A target the chain never reached is recorded as such.
  - `decide()` returns NO DECISION, and the run exits non-zero, when any target row lacks its measurement or none was
    measured (tests).
  - `tests/test_diag5.py` adds an end-to-end test of `job()` through the real chain on the toys, which must produce
    pool, plain, reach and direct.
  - The Verda script measures one real gate-rejected target first and stops if it holds no measurement.
- **One change to the reach probe, made before any valid result:** it trains on 24 pool inputs, chosen like lesson
  cases, instead of all 200, because each candidate is evaluated on every training input. The visible cases are still
  part of the training set.
- **The tree now has main's Rust core:** this branch is main 59f072c plus om2's 319c371. diag4 ran from 7ae0f24. Whether
  the plain gate still reproduces the 22 rejections is checked by the rule as fixed: more than 2 misses means no
  decision.

## Diagnosis 5: result (dg6 at c923374, appended after the run)

**Valid run.** The plain gate reproduced the rejection in 22 of 22 steps, with 0 errors. **Aggregates:**
`results/diag5/` (the `first/` one-target check is not copied).

**Decision under the rule: MIXED.**
- 8 of 22 steps are reachable, and all 8 have gate inputs outside the visible ones.
- CASE SELECTION would have needed 11; ROUTE would have needed 5 or fewer reachable.

| case set, one 10 s solve | found | passes the 40-case gate | exact on hidden |
|---|---|---|---|
| the original 8 | 22 | 0 | 0 |
| 8 chosen from the teacher's pool | 20 | 5 | 6 |
| 16 chosen from the pool | 15 | 5 | 5 |

- **14 of 22 steps** were not built exactly with any case set.
- **The enumerator probe** found no exact program in any step, even trained on 24 pool inputs. It fitted 1 to 3 programs
  in 4 steps and none in 18.
- **The ranges differ:** the gate's inputs lie outside the concept generator's envelope in 22 of 22 steps, and the
  visible inputs in none. The lesson shows the narrow range and the gate tests the wide one.
- **No mis-scoring found:** no program passed the gate while failing hidden cases, so `exact` was never contradicted.
- **Store:** M05's cause is confirmed (`TypeErr: Int is not Seq[Int]`), and `rei.lessons.keep_step` stores the step.

**Reading:**
- **Cases from the teacher's wide pool turn a third of these steps right** (6 of 22 with 8 cases). The original cases
  turned none right.
- **16 cases did not beat 8** (5 against 6). More cases means more work per candidate in the same 10 s.
- **The other 14 steps are not fixed by better cases.** They belong with the 19 not-found first failures: 33 of the 47
  misses need a different route.
