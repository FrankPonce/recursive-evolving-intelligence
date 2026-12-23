# CS-1: the first algorithm lesson (fixed-width rolling sums): preregistration (frozen 2026-12-21, before any result)

**Directive:** Astra's CS-1, relayed by the main session; it is the EDUCATED profile's first lesson. **Base:** main
`8cd2949`, branch `claude/cs1-rolling-sums`.

## Material and authorship order

1. **Evaluation tasks: authored and frozen first.** Commit `62280ec`, `experiments/CS-1/tasks/eval.jsonl`, sha256
   `90a0ae17...`. That was before any lesson code existed.
   - There are 15 tasks: 10 compositions (C-*) and 5 distractors (D-*: window maximum, non-overlapping blocks, prefix
     sums, best contiguous run, distinct values per window).
   - Each task has 5 visible cases, 25 fresh hidden cases (lengths 1 to 48, negative elements) and 4 scaling cases
     (lengths 16, 32, 64 and 128). The scaling cases are used only for execution work and are never shown to the
     solver.
   - **What the solver sees:** declared seqtypes types plus visible cases. No English, no names, no pattern tags.
2. **Lesson: authored afterwards.** `experiments/CS-1/lesson_rolling.json`. The developer supplies:
   - the types;
   - 6 worked cases, including k = 1, k = len(xs) and negative elements, with 1 <= k <= len(xs);
   - the reference Python;
   - one worked trace;
   - the update law `next = current - outgoing + incoming`.

## The language extension (every arm)

**Why it is needed:** the update law is a running state that reads two elements per step from a computed seed. REI's
language cannot express it:
- `e_scan2` starts from [0, 0] and reads one element per step;
- a body cannot open a zipped pair, because `d_head` and `d_last` are declared to return numbers.

**The extension:** `rei/scanz.py` adds one general higher-order operator, `e_zscan(f, init, pairs)`, with the body input
`[state, a_i, b_i]`.
- The pairs come in zipped because the kernel caps a node at 3 arguments.
- It joins seqtypes, `to_python` and every arm, together with the generic selectors `d_a0l` / `d_a1n`.
- The pinned enumerator builds higher-order calls only for their first data argument, so search does not propose
  `e_zscan` on its own.
- No `engine/` file changes.

## Arms (equal solve budgets)

| arm | what it is |
|---|---|
| **BASE** | current REI: the single-shot default `Rei(mode='single-shot')`, with the extension and an empty library |
| **FIXED** | BASE plus the hand-written complete procedure (`fixed_procedure.json`) installed as a library entry: the FIXED-LIBRARY baseline |
| **TAUGHT** | BASE after the lesson. `rei.lesson.learn` constructs and verifies the procedure (body from the stated law; initial state and the two streams found by REI's search on the worked cases) and stores it in `rei.library` |

**Settings:** work budget 10 reference s per solve, one `exam()` per task, learning off.

**Lesson cost:** the lesson's one-time cost is charged on its own meter and reported apart; it is not part of any solve.

## Per task, per arm

- hidden correctness: all hidden cases, kernel;
- visible fit;
- whether the program calls the acquired (or installed) procedure;
- route;
- work units;
- execution node visits and correctness on the 4 scaling cases, so execution work can be read as length and k grow.

**TAUGHT ablation.** For every TAUGHT hidden-correct solve that calls the procedure, the same REI is replayed with the
procedure removed from the library.

**Export.** One successful composed TAUGHT solution that calls the procedure and is not the bare procedure is compiled
to standalone Python (`rei/to_python.py`, with the library entry as a dependency, plus `boundary_wrapper`) and run in
the EXT-3 sandbox on the same hidden cases.

## Frozen decision rule

1. **Teaching gain established** iff all three hold for at least one composition task (C-*):
   - TAUGHT is hidden-correct on it and BASE is not;
   - TAUGHT's program calls the acquired procedure;
   - the ablation replay without the procedure is not hidden-correct.
2. **If only FIXED improves on BASE** (rule 1 fails for TAUGHT, but FIXED meets it with its installed procedure): report
   where the teaching path failed, choosing among lesson construction, storage / offering, retrieval in search, and
   composition.
3. **If neither improves:** trace one failure far enough to classify it as representation, retrieval, composition or
   budget.

**Reported and not gated:**
- wrong fits on distractors per arm (a procedure that makes rolling-sum wrong fits more likely is a cost);
- hidden-correct counts per arm on C-* and D-*;
- execution work on the scaling cases;
- the lesson's cost.

**Scope:** this one lesson only.
