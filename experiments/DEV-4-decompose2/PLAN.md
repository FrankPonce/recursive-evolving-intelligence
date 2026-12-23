# DEV-4: decompose-v2 inside REI, compute-matched (development plan)

Written 2026-12-18, before the run. Approved direction (owner + advisor) after LANG-1: 15 of the 21 missed concepts
are search failures *inside concept learning*, and the largest group is piecewise/conditional element rules.
Ex Nihilo's `decompose-v2` (§70.2) targets exactly that: conditional bodies, stateful goals, recursive subgoals,
hypothesis competition and COGITO v0 deliberation. It is already in the engine and has never been used by REI.

## Before the run (done; same commit)

- **Completeness bug.** In decompose-v2's conditional search, a predicate is checked only once, against the branch
  bodies seen so far. `tests/test_decompose2.py` reproduces it on the engine as imported. `rei/decompose2_patch.py`
  fixes it REI-side; the engine stays verbatim.
- **Integration check** (`D:/Repos/rei-build/integ.py`, three toy concepts at 20 s). Programs found by decompose-v2
  infer in REI's library context and enter memory. Two issues:
  - A conditional found for "double if ≥ 50" was a *digit-length trick* (`render`/`length`), correct only on 0..99.
    Hypothesis competition did not reject it. Cosmos's redundancy adversary kept it out of the library.
  - Clamping was not found in 20 s.

  Hence the `wide` acquisition check below.

## Arms (`run.py`)

Same plan shares, same 10 s per task, one stream per (family, arm), 5 workers. Only REI-best's decomposition peer
differs; its 60 % share is unchanged.

| arm | decomposition peer |
|---|---|
| `BESTD` | decompose-v1 (REI's default) |
| `BESTD2` | decompose-v2 as imported |
| `BESTD2+fix` | decompose-v2 with the completeness fix |
| `BESTD2nd+fix` | the same, without COGITO deliberation (isolates COGITO) |

**Material.** Fresh Sonnet families N0, N1 and N2 (`D:/automata-eval/ab1/dev5/`), from the unchanged brief and passed
by `validate-v2.py`, not read by the implementer.

| family | I/O sha256 |
|---|---|
| N0 | `49012264…e273` |
| N1 | `0d6100da…3d` |
| N2 | `43f31bf3…352b` |

**Measured:**
- L1-L3 and control hidden-valid solves;
- concept acquisition after L2 (evaluator-only, using the authors' code):
  - `raw`: an entry equals the concept on 50 curriculum-like inputs;
  - `wide`: the same on 50 inputs in −50..250, with 0-12 values;
- wrong generalizations;
- which component solved.

## Decision rule (fixed before the run; N0-N2)

1. **Adopt `BESTD2+fix` as REI's default only if all three hold:**
   - `BESTD2+fix` − `BESTD` at L1-L3 ≥ +3, with more wins than losses;
   - **and** its raw acquisition ≥ `BESTD`'s;
   - **and** its controls are no more than 2 below `BESTD`'s.
2. **Descriptive:**
   - the fix effect (`BESTD2+fix` − `BESTD2`);
   - the COGITO effect (`BESTD2+fix` − `BESTD2nd+fix`);
   - `wide` vs `raw` acquisition (identification beyond the training range);
   - wrong generalizations;
   - solves via decompose-v2.
3. **A negative result is recorded as such.** It is not followed by tuning on N0-N2.
