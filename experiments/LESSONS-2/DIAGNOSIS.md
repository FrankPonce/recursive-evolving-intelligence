# LESSONS-2 diagnosis: where do the 30 chains break? (plan, before the traced replay)

**Status:** descriptive, after the result. The 40 concepts are now spent for development. The verdict (PROMISING) is
unchanged.

**What is replayed:** the VISIBLE and SEEDED chains of ls2, step for step: `trace2.py`, with `lessons2.chain`'s loop
and the same arguments. Work budgets are deterministic, so the replay must reproduce ls2. The per-concept counts are
compared with `results/run1/rows.jsonl`, and any mismatch is reported.

**Per step:**
- position, kind (outer or element), size, depth;
- input and output kinds;
- children: total, bare, kept, failed;
- skip reason;
- outcome: found, passed the gate, exact on hidden, kept, relearned, work.

Ids, flags and counts only.

## Reading (fixed now)

**For each concept not acquired, the first taught step not kept, classed in this order:**
1. **unreachable:** a non-bare child step was not kept.
2. **final join failed, all pieces kept:** the root found nothing. **Final join found, rejected by the gate:** the root
   found a program the gate rejected.
3. **not found in the work budget:** an inner step.
4. **found, rejected by the gate:** an inner step.
5. **passed the gate, not stored.**

**Also reported:**
- every failed step's class;
- kept-wrong steps in failed concepts;
- bare skips with a constant of 10 or more;
- **one step from done:** concepts with exactly one failed taught step;
- the first failure's size, kind and types.

**What follows:** one change, aimed at the largest class and written with its switch off by default. It is judged on a
new batch of fresh concepts under a pooled rule written beforehand, not on these 40.

**Run:** `MATERIAL=<ls2's staged directory> bash experiments/LESSONS-2/verda_trace2.sh`. About 5 minutes on 4 CPUs (two
arms of ls2's chains, no control).

## Result (run tr2 at 57bf429, appended after the run)

**Integrity:** the replay matches ls2 on 80 of 80 rows, with no errors. **Aggregates:** `results/trace/`.

**First failing step:**

| first failure | VISIBLE (31 not acquired) | SEEDED (30) |
|---|---|---|
| not found in the work budget | 22 | 19 (12 outer, 7 element) |
| found, rejected by the gate | 7 | 8 (7 element) |
| final join failed, all pieces kept | 2 | 3 |

- **One step from done:** 2 for VISIBLE, 3 for SEEDED.
- **All failed steps (SEEDED):**
  - 75 unreachable (a child piece missing);
  - 26 not found;
  - 9 gate-rejected;
  - 3 roots not found.
- **The gate was right every time:** all 14 gate-rejected steps in the SEEDED trace are not exact on their hidden cases.

**Of the 19 "not found" first failures (SEEDED):**
- **8 had an offered procedure piece.**
- **11 had none:** 6 outer steps whose non-bare children are list → list library pieces (visible, but not seeded); 5
  element steps with no children at all (number → number, 4 to 7 nodes).
- Their sizes run from 4 to 17 nodes (median about 10).
- **Work:** every one of them used the step's whole first solve, 8 to 10 s.

**Reading (for LESSONS-3):**
- **A lesson search limited to steps with an offered procedure reaches at most 8 of the 19.** Seeding the step's
  library pieces too would extend it to the 6 outer steps with library children. The 5 element leaf steps have no piece
  to seed.
- **DIAGNOSIS-2's fast bare finds used an oracle vocabulary:** only the operators the program needs. They do not show
  what a search over the full table finds in 5 s.
- **The 8 gate rejections** were already relearned once and still rejected. A counterexample retry with more rounds is
  the mechanism aimed at them.
