# TEXTBOOK-3 (draft; the frozen rule is PLAN.md): fewer losses, less time, then the default gate

**Proposal: run the textbook last.** REI first solves as today. Only if she finds nothing do the picker and the six functions come in.
**Status 2026-12-23:** LAST and the profile are built and frozen in `PLAN.md`, which holds where the two differ; the default gate waits for the main session's go.

## 1. What separates wrong textbook answers from right ones: nothing usable yet

Read from TEXTBOOK-1's rows (BASE, PICK6, ALL50, PLACEBO; CEILING left out, since it shows the custodian's matches). PICK6 has 137
right and 6 wrong answers with a textbook function. **Only 3 of the 6 are not already wrong in BASE.**

| property | right / wrong in PICK6 | use as a guard |
|---|---|---|
| 3 examples only | 1 / 3 | real, but no such task in dev592, where all tasks have 8. Score +37 to +39 |
| 8 or more examples | 136 / 3 | |
| more than one behavior among the fits | 10 / 4 | refusing them: +35 |
| two or more functions | 31 / 2 | refusing them: +10 |
| program of size 7 or more | 26 / 1 | refusing them: +13 |
| found late (after 4 s) | 96 / 3 | no: the early ones are the thin 3-example tasks |
| fixed k | 84 / 4, without k 53 / 2 | no difference |
| stage | extra-candidates step 4 / 3, all others 133 / 3 | too few |
| another function in its place also fits, but differs on made-up inputs | 11 / 3 of 124 readable programs | no: it refuses more right answers |

**dev592 does not show F's problem.** Where BASE has no answer, dev592 gives 47 right and 0 wrong, F gives 51 and 11. A guard against those 11
cannot be designed on the development rows. Refusing a group pays only if fewer than two thirds of it are right; F's group stands at 82 %.

**What the rows do show:** if BASE's answer always won, PICK6 would score +50 instead of +37 on development tasks. All 9 lost tasks
come back, 2 of them now wrong. This bound ignores the time BASE's answer costs.

## 2. The one guard: `LAST`, with 2 s kept for it

Approved by the main session on 2026-12-23, to be built after `claude/py-to-rust` is merged. **Changed since the first draft:** "whatever BASE leaves" is not enough. BASE spends the
whole 10 s on 98 of its 450 unanswered tasks, and 14 of the 38 answers COMPOSE-1 newly found with the textbook lie there. Without a reserve the score would be about +24.

**How the 10 s are split**

| part | gets | without the textbook today |
|---|---|---|
| 1. BASE's stages, COMPOSE-1 to REI-best's plan | the same caps as today, but the last stage must end at **8 s** | may run to 10 s |
| 2. Once a program fits: the check of alternatives (MULTIHYP) | as today, up to 10 s | the same |
| 3. If none fits: picker, then COMPOSE-1 with the six functions | picker about 1 s (1.8 at most on the 724), COMPOSE-1 at most 1 s | not there |
| 4. NEURO-C2, if there is still no answer | what is left | what is left after 1 |

**When BASE answers, BASE's answer stays.** The picker does not run and the functions are not installed; the row must equal BASE's.

**Late BASE answers can be lost, by the work limit only:**
- **After 8 s from part 1:** lost. On the 724 there is none: the last one comes at 7.8 s. The 8 s were chosen from these rows, so other families may have some.
- **From NEURO-C2:** it runs after the textbook and with less. BASE has 2 such right answers on the 724 (8.4 and 8.5 s). Both may be lost, or replaced by a textbook answer, which can be wrong.
- Every loss is listed by time and stage in the result. None may come from any other cause; that is a check, not a hope.

**Why COMPOSE-1 only:** 38 of PICK6's 52 newly right answers came from it. The other 14 came from other stages and are given up unless COMPOSE-1 also finds them.
A textbook answer then goes through the check of alternatives like any other answer, with the little time that remains.

**What it does not fix:** F's 11 wrong answers on tasks without a BASE answer.

**My estimate on the 724, corrected:** 285 to 297 right, 10 to 12 wrong, **score +22 to +38** (first draft: +30 to +42). PICK6 has +37, so LAST probably does not beat it there. Its case is fewer
losses on other families and less wall time. On F I expect +12 to +25 against PICK6's +17.

**Build:** `REI_TEXTBOOK_PLACE` = `first` (PICK6 as it is) or `last`; nothing without `REI_TEXTBOOK`. `last` is a specialist of REI's own scheduler (`rei/scheduler.py`, placement `post`, share 0.2): the
scheduler already keeps a reserve at the end of the last stage, stops an overrunning baseline there, and runs specialists only after the ordinary stages found nothing. The caps of the other stages do not
change, and neither does the engine. `textbook.py` and the picker stay unedited. Tests: rows equal BASE's whenever BASE answers in part 1; the picker is charged only when it runs; the order and limits of
the table; nothing stays installed after a solve.

**Judged by net gain, rule frozen before the run.** Score = extra right - 2 x extra wrong, with the paired sign test, on the 724:
- **against BASE:** above 0 and p < 0.05, else LAST ends here;
- **against PICK6:** the same score computed directly between the two. Above 0: LAST is the candidate. Below 0: PICK6 stays the candidate, and LAST is kept only as a faster option.
- Reported beside it: lost BASE answers with their time and stage, median and total wall time.

**F is a reused check.** I saw F's counts by BASE answer and PICK6 answer before and while designing LAST, among them that 8 right answers were lost and 3 turned wrong. So F cannot confirm LAST; it can only
warn. One run, both comparisons, no change after it.

## 3. Speed

1. **Profile first,** one short run: time in the Python functions, in the hand-over of the counters, in the picker, in larger pools, in new kernels.
2. **LAST may already do much of it:** solved tasks pay for neither picker nor operators. That was 274 of 724.
3. **Then the operators in Rust,** metered as in `experiments/NATIVE-CORE/TEXTBOOK-OPS.md` on `claude/py-to-rust`, if they and the hand-over cause at least a third of
   the extra time that remains over BASE after LAST. If the picker is the larger part, it goes first.
4. **Aim:** median wall at most 1.2 times BASE's. Identity: every function against `textbook.py`, every allowance end, equal rows, Gate 0.

## 4. Default gate, single shot only (not approved yet)

- **Arms:** BASE, PICK6, LAST, all with the operators as they will ship.
- **Work budget:** the 724; score = extra right - 2 x extra wrong, paired sign test. Two candidates, so p < 0.025 each.
- **Real time:** 10 real seconds, three runs per arm, median score and median wall time. **A candidate must score above 0 here too.**
- **Gate 0** for the winner: workers, hash seeds, order, a cut.
- **Old path:** `REI_LEGACY_DEFAULTS=1` and one switch each give BASE's rows. Lifelong rows unchanged.
- The textbook moves into `rei/`, unchanged, labeled as taught. Lifelong gets its own gate later.

If both pass, the higher score at work budget becomes the default; at equal scores the one with fewer wrong answers.

## 5. Estimate

| step | my own work | Verda |
|---|---|---|
| LAST with tests | about 20 minutes | smoke and profile, 10 minutes |
| run on the 724, then F | 10 minutes | 20 + 20 minutes, 8 vCPU |
| operators in Rust, if the profile says so | about 1 hour | 2 to 3 build and test rounds, 10 to 15 minutes each |
| default gate | 20 minutes | about 2.5 hours, 16 vCPU, most of it real-time runs |

My minutes assume few repair rounds. The real-time part: 9 runs of about 11 minutes.

**Order:** py-to-rust is merged first, because this builds on its pool and meter code. Then LAST, profile, Rust, gate.

## 6. For the wrong answers on F's kind of task

A guard against them needs other material: tasks with known answers on which textbook fits often fail. Two sources:

- **Made-up tasks** from compositions she cannot express, mixed with ones she can. Cheap, but their mix decides the result, so a guard tuned there may not carry over.
- **Spent pools.** The main session chose CTX-1b's F tasks, stripped to flags and properties by the runner. AB-1's and AB-2's files are **not approved** and stay closed.

This is part of TEXTBOOK-3's run (`PLAN.md`, "Wrong answers"). A guard found there needs other tasks for its test.
