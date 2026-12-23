# EDEN-1 concept transfer: frozen rule (written 2026-12-21, before any result on families 61-72)

Question: does an abstraction REI learned from one mechanism (A: entering a switch toggles a state that opens distant
gates; EDEN-0 level E2) make it identify a different mechanism (B: entering a plate latches a state that raises a distant
bridge over a water channel; level EB: different roles, codes, action ids, geometry and update rule) with fewer of its
own interactions?

Fixed: A is lived once (E2 family 101, layout 1, 60 active interactions); REI's own model of A is abstracted by
`worldmodel.extract_schema` (typed relations, codes erased). B families 61-72 at level EB, exploration layout 1, transfer
layout 2. Arms: KNOWING (the schema's templates offered to the hypothesis generator) vs FRESH (no schema); same
learner, same active explorer, seed = family, budget 60 interactions (either arm may stop early).

Measures (evaluator side, `experiments/EDEN-1/transfer.py`): M = interactions until REI's state and cell programs equal
B's true mechanism on every input the world can produce (censored at 61); I = interactions to whole-model
identification (as EDEN-0); G = goal on layout 1; T = goal on layout 2 without exploring.

Rule (all must hold for "knowing better"):
1. median M(KNOWING) < median M(FRESH);
2. M(KNOWING) <= M(FRESH) in at least 8 of 12 families;
3. G and T counts of KNOWING >= those of FRESH;
4. integrity: no exceptions; determinism rerun of families 61 and 62 (both arms) gives identical results.
I is reported, not judged (the schema covers the state mechanism, not movement or blocking).

Development (not judged): families 41-46 were used to build EB, the schema and the M measure. M's input set was
narrowed during development from all code combinations to inputs the world can produce (the first version counted
impossible inputs, such as standing on water, which favoured the schema). Dev result after that: median M 9 vs 26.
