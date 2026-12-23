# ORACLE-1: where is REI's bottleneck? Factorial oracle diagnostic (development plan)

Written 2026-12-18, before any ORACLE-1 run. Proposed by the advisor (Astra) as the first step before further
mechanisms. **Diagnostic, development only.** It decides which mechanism comes next, not what REI adopts.

## Question

Is REI's L2/L3 failure mainly:
- **acquisition** (the right concepts never enter her library),
- **selection** (she has them but they drown among the other entries), or
- **compositional search** (even with exactly the right pieces, 10 s does not find the composition)?

## Design (`oracle.py`, one process per family; the authors' code runs outside the repository with `python -I`)

**Phase 1.** `Rei` with REI's default (named abstractions, memory, recursive library) learns L0 → L1 → L2, exactly as
the `rei:named` arm does.

**Phase 2.** No more learning. Every L2 and L3 task is solved under four conditions, each with the same 10 s and the
same primitives and memory:

| condition | concepts | library offered |
|---|---|---|
| A, current | learned only | all learned entries |
| B, acquisition oracle | learned + the family's 6 ground-truth concepts as opaque operators | all of them |
| C, selection oracle | learned only | only her own entries that reproduce a concept the task uses (checked on the exact values that concept is applied to in the author's code) |
| D, combined oracle | ground truth | the task's own ground-truth concepts (+ C's matches) only |

No condition is given the composition order or shape.

**Material:** the 9 development families with author code (G0, J0-J2, K0-K2, M0-M2): 180 L2 and about 179 L3 tasks.
All are tuned-on development material, which is acceptable for a diagnostic.

## Pre-registered readings (L3 hidden-valid solves, summed over families; N3 = number of L3 tasks)

| reading | condition |
|---|---|
| **Search is the dominant bottleneck** | D < 0.40 · N3: even the exact pieces, alone, are not composed in 10 s. The next work is compositional search: forward value-space search, bidirectional search with inherited inverses, indexed joins |
| **Knowledge access is the dominant bottleneck** | D ≥ 0.70 · N3: with the right pieces, search is adequate. The next work is acquisition (if B − A > C − A) or selection (otherwise) |
| **Mixed** | otherwise: both, ordered by the larger gap |

Also reported, descriptively:
- the acquisition gap B − A, the selection gap C − A, and the interaction D − B − C + A;
- the same at L2;
- L3 chains separately from concatenation and element-wise-sum shapes;
- the number of L3 tasks for which her own library holds every concept used.

**Caveat (stated now).** B and D supply concepts as opaque single operators. They are therefore an upper bound for
"perfectly learned concepts" and say nothing about how the concepts would be represented internally.

## Smoke (before this commit; M0 at 1 s per task, plus one task at 3 s and 10 s)

- **The script runs.** At 1 s: A 3/0, B 16/4, C 3/0, D 17/0 (L2/L3).
- **D's L3 = 0 at 1 s was a budget artifact.** At 10 s, D solves M0-L3-01 = c3(c1(c4(x))) via bidir, with exactly the
  chain.
- **A leak was fixed before the run.** In D, only the task's own concepts are installed as operators. Earlier, all 6
  were.
- **Observation:** deduce did not find that 3-step chain even with 5 relevant entries, because its breadth-first
  chain search also expands about 24 primitive steps per level.
