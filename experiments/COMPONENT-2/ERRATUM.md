# COMPONENT-2: erratum (2026-12-23)

**27 of the 95 batch B lessons taught a wrong program, in both arms. Without them the verdict is still GO: 31 against 23 of 68, 9 won, 1 lost, net 8, p 0.011.** The mistake is the builder's (sm0). The frozen runner and the rows stay as they are, and nothing is rerun.

## What went wrong

- Where a batch B program uses an A concept, the runner writes that concept out. `comp2.py` calls `expand_uses` with an **empty** set of higher-order operators; COMPOUND-1 passes the real set.
- With the empty set, the element variable inside a loop body of the A concept is replaced by the argument of the call. That is harmless when the argument is the plain input and wrong otherwise. Shown on a made-up program; the material was not opened.
- **Effect:** the intermediate steps of those lessons came from a wrong program. The last step still used the concept's true cases, so "acquired" was still judged correctly.
- **Why it was not caught:** COMPOUND-1's runner checks that the written-out program reproduces the cases, and `comp2.py` lacks that check. The made-up test domains did not contain the harmful shape.

## How it was found

By the identity check planned for this purpose (`comp2.py identity`), against COMPOUND-1's job cp1:

| lessons with SEEDED+H | compared | equal in outcome, steps asked and kept, and work |
|---|---|---|
| batch A | 64 | 64 |
| batch B, uses no A concept | 20 | 20 |
| batch B, uses an A concept | 75 | 48 |
| **all** | **159** | **132** |

No lesson used the type fallback. The 27 that differ lie in 20 domains and are taken as the affected ones; the 48 equal lessons rule out a further difference in the harness. The choice looks only at SEEDED+H and never at the PIECES arm.

## The result without the affected lessons (computed after the result was known)

| reading | concepts | PIECES | SEEDED+H | won / lost | net | p |
|---|---|---|---|---|---|---|
| batch B as reported | 95 | 40 | 30 | 11 / 1 | 12 | 0.0032 |
| **batch B, correct lessons only** | **68** | **31** | **23** | **9 / 1** | **8** | **0.011** |
| the same, domain as the unit | | | | 8 / 1 | 8 | 0.020 |
| of these, uses an A concept | 48 | 21 | 13 | 9 / 1 | 8 | 0.011 |
| of these, more than 8 steps asked | 21 | 8 | 2 | 6 / 0 | 6 | 0.016 |
| the affected 27 | 27 | 9 | 7 | 2 / 0 | 4 | 0.25 |

- **The verdict stands and is weaker than reported.** Work on the 68: 2,192 s against 2,849 s, 23 % less. Batch A is not affected.
- The readings and limits in `RESULT.md` keep their direction: no gain on the 20 concepts without A, and the gain sits in long lessons.
- **COMPOUND-1 is not affected.** It uses the real set and checks every program against the cases.
- **The default switch** (`claude/pieces-default`) contains none of this code.
