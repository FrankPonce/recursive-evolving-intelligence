# ARGCOMP-1: argument-preserving composition of learned procedures: preregistration (frozen 2026-12-22, before any result)

**Directive:** next-cycle item 2 (HANDOFF.md "Next cycle", Astra's audit; owner go-ahead). **Base:** main `85a378f`,
branch `claude/argcompose`.

**The question.** Can REI's decomposer transform one argument of a learned multi-argument procedure element-wise while
carrying its other typed arguments through unchanged, and so solve unfamiliar compositions with no new full-program
synthesis? Examples: `rolling_sums(map(square, xs), k)`, then an unfamiliar transform with the same argument shape.

## Material and authorship order

1. **Fresh evaluation tasks, frozen first.** `experiments/ARGCOMP-1/tasks/eval.jsonl`, commit `295838b`, sha256
   `76b1b16b...`. No line of mechanism code existed at that point.
   - There are 14 tasks: 10 argument-transform compositions (A-*) and 4 distractors (B-*: window maximum of squares,
     non-overlapping block sums of |x|, a running count of evens, a total of |x|).
   - Each task has 5 visible cases, 25 hidden cases and 4 scaling cases.
   - **What the solver sees:** declared types and visible cases only.
   - The A-tasks use transforms CS-1 never used: |x|, 2x, x mod 3, the indicators of even, positive and uppercase, and
     space.
2. **Debugging material: CS-1's six misses only.** count > 10, argmax, vowels, digits, avg and sq, from
   `experiments/CS-1/tasks/eval.jsonl`.
   - The mechanism was debugged on them (`tests/test_argcompose.py`): it reaches sq and digits.
   - argmax, avg, vowels and count > 10 are representation limits this mechanism does not address: an index-of-max
     operator, k inside a loop body, a literal character set, and a threshold beyond the element pool.
   - Never on the fresh tasks.

## The mechanism (`rei/argcompose.py`)

**The decomposition.** The target is decomposed as `outer(P(a_0, ..., a_m))` for a registered procedure P (its declared
types are recorded by `rei.lesson.register`, which the lesson and the FIXED arm call).
- **Carried arguments:** each argument is carried unchanged from the task: a task argument of a compatible type through
  the generic selectors, the whole input, or a small constant for a missing Int.
- **One transformed argument:** at most one sequence argument is transformed as `h_map(F, ·)`. F comes from REI's
  element pools, plus x + x and x * x, plus the indicator `d_ifn(B, 1, 0)` of each predicate body.
- **Outer:** `outer` is the identity or one unary reduction.
- **Typing:** types restrict every candidate before it runs (seqtypes).

**Cost and placement.** Charged as cores generated plus kernel executions. The stage takes 0.1 of a solve before REI's
plan, and the plan keeps its original seconds (TYPED-SYNTH fix 1).

**Not in the default solver.**
- The stage runs only inside `argcompose.installed()`, which the EDUCATED profile's arms enter and REI's defaults never
  do.
- It does nothing without a registered procedure.
- Check in this run: arm BASE+AC must equal BASE task by task.

## Arms (equal solve budgets)

| arm | what it is |
|---|---|
| BASE | the single-shot default with the EDUCATED language (`rei.lesson.educated()`), as in CS-1 |
| FIXED | BASE plus the hand-written rolling-sum procedure, registered |
| TAUGHT | BASE after the CS-1 lesson (procedure constructed by REI and registered) |
| BASE+AC, FIXED+AC, TAUGHT+AC | each of the above plus argument-preserving composition |

**Settings:**
- work budget 10 reference s per solve, one `exam()` per task, learning off;
- the lesson's one-time cost is reported apart;
- per task: hidden and visible correctness, whether the program calls the procedure and whether through a transformed
  argument, route, units, and execution visits on the scaling cases;
- for TAUGHT and TAUGHT+AC: an ablation replay with the procedure removed from the library and the registry.

**Also run, descriptive only:** the same six arms on CS-1's 15 tasks (the debugging set).

## Frozen decision rule (fresh tasks only)

**ARGUMENT-PRESERVING COMPOSITION GAIN ESTABLISHED** iff both hold:
1. for at least one A-task, all of the following hold:
   - TAUGHT+AC is hidden-correct on it and TAUGHT is not;
   - the TAUGHT+AC program calls the acquired procedure through a transformed argument;
   - the ablation replay without the procedure is not hidden-correct;
2. distractor wrong fits (B-tasks) of TAUGHT+AC are not higher than TAUGHT's.

**Otherwise NOT ESTABLISHED.** Then trace one A-task failure far enough to classify it as representation, retrieval,
composition or budget.

**Reported and not gated:**
- FIXED+AC vs FIXED, which is the same comparison with the hand-installed procedure;
- hidden counts per arm;
- execution work on the scaling cases;
- BASE+AC = BASE (integrity);
- one exported TAUGHT+AC solution with a transformed argument, as standalone Python run on its hidden and scaling cases.

**Scope:** this one mechanism. The not-addressed limits (index-of-max, k inside bodies) are separate future lessons.
