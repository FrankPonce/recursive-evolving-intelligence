# PEER-METER: plan and rule (frozen with the runner, before any benchmark result)

Development material only. Work 10 s, native3, one iteration. Diagnosis: `DIAGNOSIS.md`.

## Question
Does holding macfac-v1 and conceptgraph-v1 to their share, with macfac-v1's guard sized from that share, add solves? Or is it better
to give conceptgraph-v1's share to the stages that run out?

## Arms (`REI_PEER_SHARE`, off by default)
- **OFF**: today's defaults (claude/audit-candidate a1f43ba).
- **A**:
  - macfac-v1's guard takes at most half of its share (metered work) and at most the old 20,000 candidates. Its
    memory-guided composed search gets the rest; before, it got 0 candidates at 10 s.
  - Direct recall always completes. A program already found is always returned.
  - Both peers stop at their share, checked before every graph concept, chain and candidate, at the same check in Python
    and native. Under a wall budget the same checks read the clock.
- **B**: A, and conceptgraph-v1's graph is reused between solves while the memories, operators and limits are unchanged.
  - **Accounting change:** the graph is charged nothing on any use, the first included. Rows carry `v8+graph0`.
- **C**: A's macfac-v1 change, with conceptgraph-v1 out of the plan. Its share of the allowance goes to deduce and bidir in
  proportion to their present shares; macfac-v1 and decompose-v1 keep theirs.
  - Single shot: deduce 0.20 -> 0.235, bidir 0.20 -> 0.235, macfac-v1 0.07, decompose-v1 0.46 of the allowance.
  - Lifelong: deduce 0.10 -> 0.123, bidir 0.20 -> 0.247, macfac-v1 0.07, decompose-v1 0.56.
  - **Selection bias:** C was chosen from the failure profile of the 592 dev592 tasks (work 10 s). Its dev592 gain is therefore
    development evidence, fitted to the same tasks. dev83 and SM55 did not inform it.

That profile (reference s spent / allotted, stage finds, not final answers; supplied by the main session, not rechecked here):

| stage | spent / allotted | finds |
|---|---|---|
| macfac-v1 | 536 / 283 | 67 |
| conceptgraph-v1 | 763 / 274 | 3 |
| decompose-v1 | 516 / 1075 | 5 |
| deduce | 969 / 1226 | 343 |
| bidir | 957 / 1017 | 81 |
| compose1 | 581 / 878 | 324 |

## Expectation, stated before the run
**+3 is unlikely for A and B.** C is the most plausible of the three, because deduce and bidir find far more per second.
- `traces.txt`: only 107 unsolved tasks (97 in dev592, 10 in dev83) exhaust their allowance, and freeing the overrun gives them
  about 1.7 s each. decompose-v1, which inherits it, uses 48% of what it already gets.
- `probe_arms.txt`: with A on the 14 SM tasks of the probe, both peers spend 1.0 times their share (before: `probe.txt`), and the
  composed search generates about 500 candidates per solve. The probe tasks gained no peer find in A or B.
- In A, conceptgraph-v1 does not finish building its graph on the smallest shares, so there it finds nothing.
- Risk: recalled programs get a shorter guard (20,000 candidates before, about 1,000 to 2,000 now), so wrong fits can rise.

## Rule (the brief's, applied to each arm against OFF)
1. **Single shot**, dev592 + dev83 + SM55, 724 tasks. Hidden-valid up by at least 3 in total, no set down by more than 2, wrong
   fits up by at most 2 in total.
2. **Lifelong**, the PHASE-ACCOUNTING streams (8 dev592 streams x 8 sessions). Hidden-valid not lower, wrong fits up by at most 3.

Both parts pass: into the defaults. Only the first: into the single-shot profile. Otherwise the arm stays off.

If several arms pass part 1, the one with more single-shot hidden-valid goes in. On a tie the simplest: C (removes a mechanism), then
A, then B (adds a cache and an accounting change). Its own part 2 then decides whether it also enters the lifelong default. If none
passes part 1, the item closes with the diagnosis as its result.

An arm that fails part 1 cannot be adopted, so its lifelong run is skipped (the smoke runs all of them).

## Gates (no verdict if one fails)
- Unit tests, including Python against native and a fresh process against a warm one.
- OFF is identical to a1f43ba: all single-shot rows, and one lifelong stream when a lifelong part runs.
- Each arm, single shot: 8 workers in task order against 5 workers in reverse order give identical rows. This is the test on the
  real benchmark that arm B's cache does not leak into charged work.
- Every task has a row, and no row is an error.

## Reported beside the rule, not deciding
- Per stage and arm: work spent and allotted, finds, reference seconds per find.
- Every changed macfac-v1 answer with its hidden outcome (find or final answer), and every task whose outcome changed.

## Limits
Development tasks that REI was tuned on. The lifelong streams reorder the same tasks, so they are not independent. No wall-clock
run. One local check without a work budget (one task, native): with A and B both peers end at their share on the clock (0.30 s and
1.00 s). Today macfac-v1 ends after 0.05 s there, because native search passes its candidate count quickly, so under a wall budget
A gives it more time, not less. Nothing here supports a wall-clock claim.

## Seen before the freeze
- The probes above, and a local run of the runner and the verdict on 8 SM55 tasks at work 4 s: OFF 3 valid, A, B and C 4 valid each (the
  same extra task, SM0-D2-modk32-P, by decompose-v1). The rule and the arms were not changed after it, except that C was added on the
  main session's request, before C had been run on any task.
- The lifelong part of the verdict was exercised on saved PHASE-ACCOUNTING rows only.
