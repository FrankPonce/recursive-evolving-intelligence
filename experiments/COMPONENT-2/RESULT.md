# COMPONENT-2: result

> **Corrected 2026-12-23, see [`ERRATUM.md`](ERRATUM.md):** 27 of the 95 batch B lessons taught a wrong program in both arms, a fault of the runner. Without them: 31 against 23 of 68, 9 won, 1 lost, net 8, p 0.011. The verdict stays GO. The numbers below are the run as frozen.

**Verdict under the frozen rule: GO.** On the 95 batch B concepts, SEEDED+H+PIECES acquired **40**, SEEDED+H 30 and CONTROL (no lesson) 4. 11 concepts won, 1 lost, concepts kept wrong 1 against 2: **net 12, one-sided p 0.00317**. SEEDED+H+PIECES is recommended as the lesson procedure.

Freeze 11bd13c, job cp2, 2026-12-23, 8 vCPU (AMD EPYC 9655), 8 minutes. 477 of 477 rows, 0 errors, 0 step errors, the native backend in every row, material hashes as frozen. One run. Development evidence: same-vendor material, shared with COMPOUND-1. Files: [`results/cp2/`](results/cp2/).

## Beside the verdict

| reading | concepts | PIECES | SEEDED+H | won / lost | net | p |
|---|---|---|---|---|---|---|
| **batch B (the rule)** | **95** | **40** | **30** | **11 / 1** | **12** | **0.00317** |
| batch B, the domain as the unit | 25 domains | | | 11 up / 1 down | 12 | 0.00317 |
| batch B, missed without a lesson | 91 | 36 | 26 | 11 / 1 | 12 | 0.00317 |
| batch B, not known from earlier sets | 88 | 37 | 28 | 10 / 1 | 11 | 0.00586 |
| batch B, uses an A concept | 75 | 30 | 20 | 11 / 1 | 12 | 0.00317 |
| batch B, uses none | 20 | 10 | 10 | 0 / 0 | 0 | 1.0 |
| batch A | 64 | 37 | 35 | 3 / 1 | 2 | 0.31 |

By the length of the lesson (steps the teacher asked):

| asked steps | batch B: concepts | PIECES | SEEDED+H | both batches: concepts | PIECES | SEEDED+H | won / lost | p |
|---|---|---|---|---|---|---|---|---|
| up to 4 | 17 | 6 | 6 | 81 | 43 | 41 | 3 / 1 | 0.31 |
| 5 to 8 | 54 | 24 | 20 | 54 | 24 | 20 | 5 / 1 | 0.11 |
| more than 8 | 24 | 10 | 4 | 24 | 10 | 4 | 6 / 0 | 0.016 |

- **Work** on batch B: 2,740 s against 3,633 s, 25 % less. Batch A: 899 s against 1,188 s.
- **The stage** ran on 372 steps of batch B, found a program on 284, and the gate rejected 11 of those. On batch A: 106, 86 and 6.
- **Pieces kept wrong** on batch B: 6 against 5. No type fallback was used and no piece failed to store.
- **The final step** was built by the piece stage itself in 11 of the 14 wins of both batches.

## Against the plan

The plan expected about 17 wins from COMPONENT-1's rates. There were 11. The gain is real by the rule and smaller than on the concepts the stage was designed on (12 won of 80 there, 11 won of 95 here). The pattern by length, found after COMPONENT-1 and written down before this run, appeared again.

## Limits

- **All 11 wins are in the 75 concepts that use an A concept.** The 20 others stand at 10 against 10. Those 20 are few, and only 4 of them have lessons of more than 8 steps (20 of the 75 do), so this run cannot tell the effect of building on A from the effect of length. The gain is not shown for concepts without such a part.
- **The gain sits in long lessons:** 10 against 4 above 8 steps, and no difference on batch B's lessons of up to 4 steps. Batch A alone is not separable from chance. The splits by length are descriptive.
- **"Use every kept piece" is help from the teacher.** It comes from how the teacher cut the program. The result says REI learns more from lessons with this help, not that she searches better alone.
- **Every lesson started from an empty REI.** The result does not say whether earlier lessons help later ones. That is COMPOUND-1, which runs with SEEDED+H.
- **Same-vendor material:** author, witnesses and tasks come from models of one vendor, and every concept has a witness of at most 28 nodes in REI's own operators.
- **Measured with the name filter as it was:** the stage never tries `d_last`, `d_tail` and `d_take`. The fix (`KEPT_NAME_FIX`) was not tested here.
- The library fix under test in LIB-RESTORE was on in every arm, so this run says nothing about it.

## Identity check (added 2026-12-23, after COMPOUND-1's run)

132 of 159 SEEDED+H lessons equal COMPOUND-1's, with the same outcome, steps and work. The other 27 are all batch B concepts that use an A concept, and they exposed a fault in this runner: [`ERRATUM.md`](ERRATUM.md).
