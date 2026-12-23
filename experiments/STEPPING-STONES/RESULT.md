# STEPPING-STONES: result (2026-12-22)

**Run:** freeze `aee0301`, job rei-build/sts1, launched by the main session. Verda, AMD EPYC 9655, 8 workers, 18 minutes,
exit 0.

**Material:** 16 concepts with their parts, placebo parts and transfer tasks, written by a same-vendor model (mbx), which
also wrote the witnesses. The three SHA-256 hashes match the freeze. Development evidence.

**Aggregates:** `results/run1/` (`alone-summary.json`, `lessons-summary.json`, `exam.json`, `summary.log`, `witness.log`,
`env.txt`, `data_sha256.txt`, `unit.log`, `run.log`). The row files hold REI's kept programs or task ids and are not
committed.

## Verdict under the frozen rule

**"Material out of reach", no verdict on pieces.** Integrity rule 4 fails: with each part tried alone at 60 reference
s, 15 of 43 parts were acquired, and 22 were needed.

The other conditions would not have passed either. They are reported for completeness only:

| condition | needed | got |
|---|---|---|
| 1. transfer score B ≥ A + 4 and B ≥ D + 4 (64 tasks) | B ≥ 7 | B 4, A 3, D 3 |
| 2. acquisition B ≥ A + 3 and B ≥ D + 3 (16 concepts) | B ≥ 5 | B 4, A 2, D 2 |
| 3. the 724: no set below −2 | every set ≥ −2 | B: dev592 −1, **dev83 −5**, SM55 0 |
| 4. integrity: half of all parts alone at 60 s | 22 of 43 | **15 of 43** |
| 5. gate: at most 10 % of kept pieces wrong on hidden cases | ≤ 10 % | 0 of 20 parts and 0 of 4 targets (B); 0 in every arm |

Integrity checks: every witness was exact (166 of 166, on 40 cases each); there were no error rows and no cap binding
(own entries were always all offered).

## Numbers (descriptive)

**Parts alone** (43 parts):

| | 10 s | 60 s |
|---|---|---|
| all | 13 | 15 |
| short group | 10 of 20 | 11 of 20 |
| long group | 3 of 23 | 4 of 23 |
| list input | 11 of 37 | 13 of 37 |
| number input | 2 of 6 | 2 of 6 |

**Lessons, all 16 concepts:**

| | A | B | C | D |
|---|---|---|---|---|
| targets acquired | 2 | 4 | 4 | 2 |
| transfer score (right, wrong) | 3 (5, 1) | 4 (6, 1) | 4 (6, 1) | 3 (5, 1) |
| chain / non-chain score | 3 / 0 | 4 / 0 | 4 / 0 | 3 / 0 |
| parts found / kept / kept wrong | – | 23 / 20 / 0 | 23 / 20 / 0 | 31 / 30 / 0 |
| kept as named entry / procedure | – | 8 / 12 | 8 / 12 | 13 / 17 |
| teacher answers | 340 | 1,360 | 1,360 | 1,280 |

**Where the gains are:**
- Every acquisition and every transfer point is in the short group. The long group: 0 targets acquired and transfer
  score 0 in every arm.
- Without S05 and S07: acquired A 2, B 3, D 2; transfer A 2, B 3, D 2.
- Exact except the empty list: equal to the plain counts (transfer B 7 versus 7 exact on all hidden cases; targets
  4), so the shared empty-list input changed nothing.

**The 724** (adoption score against BASE):

| | dev592 | dev83 | SM55 |
|---|---|---|---|
| A | −3 (1 opened, 4 lost) | −3 | 0 |
| B | −1 (7 opened, 8 lost) | −5 (3 lost) | 0 |
| C | −1 | −5 | 0 |
| D | −9 (9 lost) | −12 | −1 |

## Five questions from the main session (counts only)

**1. B and C are identical in every number. Did C's shuffle take effect?**
- **Yes, the order changed.** Computed from the frozen seed: the shuffle changed the order for 10 of 16 concepts (11
  concepts have 3 parts, 5 have 2).
- **Identical totals are possible under the plan** if no part's outcome depends on an earlier kept piece or on the
  share of time its position gets. Same kept pieces then give the same 724 rows, and the 724 rows of B and C are
  identical row by row.
- So the identity is itself a sign that the parts did not build on each other here. The per-stone records would
  confirm it, but they are in `lessons.jsonl`, which holds kept programs and is not opened by the builder (custodian
  check requested).

**2. BASE on dev83 reads 25 right / 11 wrong; the scoreboard is 25 / 6.**
- The harness's exam step counts a "wrong" answer differently from bench_mode. It counts any returned program that is
  not exact on the hidden cases, including tasks with no hidden cases (its `ok` is false on an empty list) and programs
  that do not fit the visible cases.
- bench_mode counts a wrong fit only when the program fits the visible cases and hidden cases exist and fail.
- The 25 right agree. The extra 5 "wrong" are of those kinds. Which kind is not recorded in the rows; counting dev83's
  tasks without hidden cases would settle it, and the dev83 file is not on the builder's machine.
- The definition is the same for BASE and every arm, so the adoption scores are internally consistent. The wrong
  counts are not the scoreboard's.

**3. B found 23 parts against 15 acquired alone at 60 s. How many of the extra used an earlier piece?**
- **This compares found with acquired.** At 60 s alone, 23 parts were also *found* (a visible fit), of which 15 were
  exact on hidden cases.
- In B, 23 were found and 20 kept, all 20 exact on hidden cases. So B acquired 5 parts more than alone.
- Alone, 8 parts had a visible fit that failed the hidden cases, and 5 of those were right on the as-shown cases only.
  B relearned 8 parts after a gate mismatch.
- **Reading:** the 5 extra acquisitions most likely come from relearning with the gate's wide-domain cases, not from
  earlier pieces. That fits question 1, where order changed nothing.
- Whether any kept program calls an earlier piece needs the kept programs (custodian count requested). Nothing in the
  rows shows pieces building on each other.

**4. dev592 in B: 7 opened, 8 lost.**
- **Opened:** none of B's 7 is opened by A, and D (placebo pieces) opens none. So the openings come from B's specific
  pieces, not from carrying pieces in general. Whether each opened program calls a kept piece is not recorded: the
  exam rows hold ids and flags, not programs.
- **Lost:** 7 of B's 8 losses are also lost by D, so they come from carrying any kept pieces, not from what they are.
  7 of the 8 end with no program, which fits work spent on the widened search. 1 ends with a different, wrong first
  fit.
- The same pattern holds on dev83: 3 lost, 2 shared with D, 2 with no program, 1 wrong.

**5. The 28 parts not acquired alone: how far below reach?**

| part size (nodes, a constant = 1) | acquired alone at 60 s |
|---|---|
| ≤ 4 | 9 of 9 |
| 5 to 7 | 4 of 21 |
| 8 to 11 | 2 of 8 |
| 12 or more | 0 of 5 |

- Median size of the not-acquired parts: short group 6.5 nodes (list input) and 5 (number input); long group 7.5 (list)
  and 12 (number). Acquired parts: medians 3 to 4.5.
- 8 of the 28 had a visible fit that failed hidden cases; 5 of those were right on the as-shown cases only, so near
  misses that the wide domain exposed.
- **Reading:** the reach wall for parts sits at about 5 nodes, far below the 15-node ceiling the specification
  allowed. The long group's parts mostly lie above it.

## What this shows and what it does not

**Shows (development material, one run):**
- A teacher's parts of 5 nodes or more are mostly out of reach of a single search, even alone at 60 s. So the material
  did not test the method.
- The gate kept no wrong piece in any arm (0 wrong among 82 kept pieces: 70 parts and 12 targets across the four arms),
  and rejected no right one in these counts. One run on new material; that is the gate's first measurement on its
  own terms.
- Carrying kept pieces costs solves on dev592 and dev83: most losses are shared with the placebo arm.

**Does not show:**
- Whether pieces help when the parts are within reach. No verdict was allowed.
- Whether the parts build on each other. B equal to C suggests not here, but the kept programs were not inspected.

**Limits:**
- The exam step's "wrong" definition differs from the scoreboard's (question 2).
- Teacher answers differ by arm (A 340, B 1,360, D 1,280). B against D is the fair comparison for pieces.

## Custodian counts after the result (mbx, from sts1's `lessons.jsonl`; totals only; added 2026-12-22)

These come after the result and do not change the verdict.

**(a) B and C:** the part records are identical up to order for 16 of 16 concepts. So are the kept programs, the target
records and the transfer records. The shuffle changed the order for 10 concepts; for the other 6, C is B by
construction. This confirms question 1's reading: order made no difference here.

**(b) The 5 parts B kept that were not acquired alone:** all 5 were relearned after a gate mismatch, and none calls an
earlier piece. Only 2 of the 5 had an earlier kept piece they could have called. **None of B's 20 kept parts calls
another piece**, by name or written out in full. Parts did not build on each other.

**(c) Targets:** all 4 of B's acquired targets call a kept piece, so the pieces were used where B learned more than A
(4 against 2). For the 6 right transfer answers the file holds flags only. 1 of the 6 is a task A does not get right.
mbx will re-solve those 6 with the frozen code and B's kept pieces and report it separately, marked as a reproduction.

**(c), reproduction (mbx, not a reading of the run):** with the frozen code, B's kept pieces, the same visible cases and
10 s, all 6 transfer tasks again came out right.
- 5 of the 6 programs call a kept piece: 3 the kept target, 2 a kept part. The 6 are 4 chains and 2 non-chains.
- The reproduced programs could differ from the run's own.
- Only 1 of the 6 is a task A misses, so calling a piece is not the same as needing it.

**Runner fault** (for a later version; the frozen run stays as it is):
- **What happens:** in `keep_step`, `taught.store()` registers a procedure before the check that its stored form runs
  like the found program. If that check *raises*, the `except` branch returns "not kept (procedure: ValueError)"
  without removing the procedure.
- **Effect:** in B and C, 2 of the 20 parts counted as kept have that store label. They stayed registered (14 in
  `kept_procedures`, against 12 stored as procedure) and went into the 724 step. A and D have none.
- **Neither is among the 5 parts in (b).** The kept-wrong count is unaffected: both passed the gate and were exact on
  hidden cases. The store split (procedure 12) undercounts by 2.

## How pieces were offered: a limit read from the code (annotation, 2026-12-22)

This is read from the code, not a measured cause. The verdict and every number above stay as they are.

- **Procedures were hidden from ordinary search.** Every kept piece that is not list → list was stored as a learned
  procedure. Whenever REI held a procedure, `stones.solve` (experiments/STEPPING-STONES/stones.py:237) solved inside
  `relevant.installed()`. That context sets `taught.HIDDEN[0] = True` (rei/relevant.py:243), and `taught.install` then
  adds no procedure to the operator table (rei/taught.py:157). So DEDUCE, BIDIR's enumerator and REI-best never saw a
  procedure piece.
- **The only route to a procedure was `relevant._search`** (rei/relevant.py:121, called from `stage` at line 197). Its
  grammar is:
  - one call of one procedure on the task's input;
  - then nothing, one unary list operator from `taught.UNARY`, or DEDUCE on the call's values alone.
- **What that grammar cannot express:** a program with two procedure calls, a procedure call next to another use of
  the input, or a procedure call inside a map or filter body.
- **List → list pieces were not affected:** they were library entries, named operators that every stage saw.
- Whether this limit caused any particular failure is not measured here.

## Annotation (2026-12-23): the hidden-helper fault

This is annotation only. The verdict and every number above are unchanged.

- **The fault:** this experiment solved with learned procedures hidden from ordinary search (rei/relevant.py
  `installed()`, `taught.HIDDEN`). Under that setting, a kept library entry (a list piece) that calls a learned procedure
  stops running, because its helper is hidden. sm0 found this; LESSONS-3 measured it.
- **What it means here:** where the run kept such pieces, results that depend on them may be understated, and a
  negative result may be more negative than the mechanism deserves. How much is not known: whether any kept piece here
  called a procedure is not recorded.
- **Since 2026-12-23**, rei/taught.py keeps such helpers visible by default (`taught.HELPERS`; see
  experiments/LESSONS-3/RESULT.md). The behavior is identical whenever no library entry calls a procedure.
  `REI_TAUGHT_HELPERS=0` restores the behavior this run had, for exact replays.
