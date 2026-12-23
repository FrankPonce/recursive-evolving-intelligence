# CASES-1: result (2026-12-23)

**Run:** freeze `27da2fb`, job ca1, launched once by the main session. Smoke first, 0 errors. 505 cases were replaced,
and no step fell back to its original cases. **Development evidence on LESSONS-3's spent 80.**

**Aggregates:** `results/run1/` (`summary.json`, and `rows.jsonl` with ids, flags and counts).

## Verdict under the frozen rule

**A positive net (+1), too small to separate from chance (one-sided sign test p = 0.5).** SEEDED+H+CASES acquired 34 of
80 against SEEDED+H's 33:
- 3 wins (M15, M17, M18), 2 losses (M22, M64), 0 extra concepts kept wrong.
- The baseline reproduces LESSONS-3's 33.

This is at the low end of my estimate written before the run (+1 to +3, most likely +2).

**Decision (main session):**
- The switch stays off.
- The frozen rule says a positive net justifies a test on fresh concepts. No fresh batch is spent on this alone. Case
  selection may join the loop-body test as a second arm if that test earns a fresh batch.
- No variants of case selection in the meantime.

## How diagnosis 5's 6 steps became 3 wins and 2 losses

Read from the rows. Kept steps are given as kept / taught in the concept's chain.

| concept | in diagnosis 5's 6 | SEEDED+H | SEEDED+H+CASES | reading |
|---|---|---|---|---|
| M15 | yes | missed, 4/7 | **acquired**, 7/7 | the fixed step opened the rest of the chain |
| M17 | yes | missed, 4/9 | **acquired**, 9/9 | the same |
| M18 | yes | missed, 4/10 | **acquired**, 10/10 | the same |
| M39 | yes | missed, 5/10 | missed, 8/10 | got further; a later step still failed |
| M79 | yes | missed, 5/9 | missed, 6/9 | got further; a later step still failed |
| M63 | yes | missed, 4/8 | missed, 4/8 | no change in the full chain |
| M22 | no | **acquired**, 6/6 | missed, 1/6 | the wide-pool cases broke an early step that passed with narrow cases |
| M64 | no | **acquired**, 5/5 | missed, 2/5 | the same, and one kept piece was wrong |

**Why 6 became 3 wins and 2 losses:**
- **3 of the 6 completed.** Two got further but met a later failure, as the trace's per-step rates (about 85 %)
  predicted.
- **1 of the 6 (M63) did not repeat its diagnosis-5 success.** There the step was solved once with its children as
  witness subtrees. In the chain it is solved with REI's own kept pieces and its own seeds.
- **The 2 losses are steps that passed with the generator's narrow cases** and failed with cases chosen from the wide
  pool. I expected 0 to 2 losses.
- **Overall:** kept outer steps rose from 158 to 166, kept element steps fell from 162 to 158, and kept-but-wrong pieces
  went from 3 to 4.

## Limits

- One run, development material shaped by diagnoses on these concepts, same-vendor author.
- The cases came from one fixed choice rule, with 8 cases.
