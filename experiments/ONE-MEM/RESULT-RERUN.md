# ONE-MEM rerun result (2026-12-23): GOES FORWARD to stage 2

**Rule:** `PLAN.md`, unchanged, the owner's net-gain rule: net score above 0 against ONE, and a one-sided paired sign
test over the distinct tasks that change, p < 0.05. The rerun's changes are in `RERUN.md`:
- the overshoot fix;
- test fixes;
- the ONE arm run on the same tree;
- the unit gate before the arms, refrozen at 38267b6 after om2 stopped at it.

**Run:** job om3 on Verda (16 vCPU) by the main session, code 38267b6, once: exit 0, 49 minutes. Output outside git:
`rei-build/om3/out/results/one-mem-rerun/`. Aggregates here: `results/verdict-rerun.json`, `results/lr1_comparison.json`.

**Earlier jobs** keep their records: om1 is NO VERDICT (`RESULT.md`); om2 stopped at the unit gate with no arm run
(`RERUN.md`).

## Verdict under the frozen rule: GOES FORWARD (to stage 2, spent F0–F7, custodian-run)

**Every gate passed:**
- unit tests: the four modules alone, then 203 modules and 1,312 tests one process each; only the known set failed;
- all 8 streams and sessions present, with the same solves in both arms;
- no errors;
- determinism: the ONE-MEM rerun was identical;
- **0 charged-work violations.**

| | right | wrong |
|---|---|---|
| ONE (this tree, 59f072c with the Rust core) | 1807 | 43 |
| ONE-MEM | 2014 | 60 |

- **Net score +173**, positive in **8 of 8** streams (+2 to +31).
- **Distinct tasks: 50 better, 19 worse; one-sided sign test p = 0.000122.** Streams, a reading: 8 of 8, p = 0.0039.
- **Without exact recall: +183** (stated next to the verdict).
- **A set that gets worse, stated next to the verdict: eval controls, net −13.**
- **The ONE arm on the Rust core reproduces lr1 (77db0c3) exactly:** 0 rows differ in all 8 streams
  (`lr1_comparison.json`).
- **The outcomes are identical to om1's row for row.** The overshoot fix and the gate changes moved no answer; om1's
  descriptive numbers now have a valid verdict.

**Target readings (net, no cutoff):**
- eval level 3: +43; right 59 against ONE's 16, and LL's 49 in lr1;
- learn level 2: +55;
- cold level 3: +27.

## Losses, with the same weight
- **Transitions ONE → ONE-MEM** (rows, distinct tasks):

  | transition | rows | distinct tasks |
  |---|---|---|
  | none → right | 241 | 54 |
  | wrong → right | 12 | 3 |
  | right → none | 37 | 16 |
  | right → wrong | 9 | 3 |
  | none → wrong | 20 | 7 |

- **Right → wrong, 9 rows (3 tasks): every one with a memory involved** (exact recall or activated memories).
- **Right → none, 37 rows (16 tasks): no memory was activated or used in these solves, but recall ran.** The search had
  the allowance minus recall's work (up to 0.15 s), and the arms' learning histories differ. Which of the two lost each
  row was not isolated.
- **Eval controls, net −13, 9 rows, 3 tasks:**
  - S2-B-C-10 in 5 streams went right to wrong through exact recall: a stored program fits the control's visible cases
    but not its hidden ones;
  - S2-B-C-05 in 2 streams went right to wrong through compose1, with 4 memories activated;
  - S1-B-C-06 in 2 streams went from no answer to wrong, through an activated memory.
  - None of the 9 lost rows ends with no answer; they are not recall-work losses.
- **Wrong answers rose from 43 to 60.** 28 wrong rows used a memory; in 2 the memory was itself wrong on its source
  task's hidden cases.
- **Exact recall:** 391 rows, 381 right and 10 wrong. **0 were the same visible task met again:** every exact recall
  was a memory of another task.

## Work
- Recall never reached its cap. In the last session it took 0.107 s per solve on average, at most 0.150 s, with 77.8
  memories stored.
- **Stage work, mean reference s per solve, on solves with memories activated (1,671) and without:**

  | stage | with memories | without |
  |---|---|---|
  | deduce | 1.51 | 1.67 |
  | bidir | 0.94 | 1.80 |
  | decompose-v1 | 0.29 | 2.29 |
  | conceptgraph-v1 | 0.11 | 0.57 |
  | macfac-v1 | 0.11 | 0.57 |

  Solves with activated memories end sooner, more often with an answer.

## Limits
- **Development evidence:** these 8 streams are where the gap was found and where they suggested the mechanism.
  Stage 2 on the spent F0–F7 streams is the stronger test; no default changes before it, as frozen.
- One replicate; the 8 streams reorder the same 4 families.
- The Learner's evidence check still runs outside the allowance in both arms (`PLAN.md`).

## Owner decision (2026-12-23, after this result was known): adopted without stage 2
- **What the plan required:** `PLAN.md` required stage 2, on the spent F0–F7 streams, before any default change. The
  owner dropped that step **after the stage 1 result was known**: validate the end product hard, but do not run several
  passes for every single change.
- **What follows:** ONE+MEMORY is adopted as the lifelong default (`rei/defaults.py` `LIFELONG_MEMORY`;
  `REI_ONE_MEMORY=0` gives ONE exactly). F0–F7 moves into the single validation of the combined REI. Stage 2
  (`STAGE2.md`, frozen at 69d3e1c / 50000fe) did not run as a separate gate.
- **Said plainly:**
  - the gain is shown on the dev592 streams S0–S3 only, the material where the gap was found and that suggested the
    mechanism;
  - it has not been tested on material the mechanism has not seen;
  - eval controls got worse (net −13, 9 rows on 3 tasks: wrong answers with a memory involved);
  - wrong answers rose from 43 to 60 against ONE.
- The frozen text above is unchanged.
